"""Vortex — one place that owns every local LLM on this machine.

Two surfaces:
- Universal (OpenAI Chat Completions): /v1/models, /v1/chat/completions
- Management: /api/catalog, /api/status, /api/models/{id}/load, .../unload,
  /api/operations/{id}
"""

from __future__ import annotations

import json
import logging
import os
import random
import signal
import sys
import time
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import psutil  # type: ignore[import-untyped]
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse
from starlette.background import BackgroundTask

from .answers import clean_answer, failure
from .catalog import Catalog, CatalogEntry, load_catalog, save_local_entries
from .catalog_routes import register_catalog_routes
from .context_limits import ContextLimits, cover_running
from .discovery import DiscoveredModel, Wrapper, discover_wrappers
from .engine_routes import engine_users, register_engine_routes
from .engine_updates import EngineUpdates
from .labels import publisher_for
from .lifecycle import (
    SCAN_UNKNOWN,
    Lifecycle,
    PortConflictError,
    SidecarStore,
    as_pid,
    log_stale_sidecars,
)
from .live_client import MeteredClient
from .live_routes import register_live_routes
from .live_speed import LiveSpeed
from .manager import BusyError, Manager, MemoryConflict
from .memory import (
    estimate_ram_total_gb,
    estimate_ram_used_gb,
    loadable_gb,
    model_rss_gb,
    ram_used_source,
)
from .model_history import ModelHistory
from .model_identity import describe_model
from .mtplx_packs import discover_all_models
from .operations import OperationStore
from .residency import Residency
from .restart import spawn_relauncher
from .speed_averages import SpeedAverages
from .speed_routes import register_speed_routes
from .thinking import ThinkingStore, with_thinking
from .thinking_routes import register_thinking_routes
from .ui import UI_PAGE

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[2]


def build_app(
    catalog: Catalog | None = None,
    sidecar_dir: Path | None = None,
    wrapper_discovery=discover_wrappers,
    model_discovery=discover_all_models,
    on_shutdown: Callable[[], None] | None = None,
    on_restart: Callable[[], None] | None = None,
    local_catalog_path: Path | None = None,
    speed_results_path: Path | None = None,
    history_path: Path | None = None,
    engine_updates: EngineUpdates | None = None,
    live_speed_path: Path | None = None,
    thinking_path: Path | None = None,
) -> FastAPI:
    if catalog is None:
        local_catalog_path = local_catalog_path or _REPO_ROOT / "config/catalog.local.json"
        catalog = load_catalog(_REPO_ROOT / "config/catalog.json", local_path=local_catalog_path)
        history_path = history_path or _REPO_ROOT / "data/model-history.json"
        live_speed_path = live_speed_path or _REPO_ROOT / "data/live-speed.json"
        thinking_path = thinking_path or _REPO_ROOT / "data/thinking.json"

    history = ModelHistory(history_path)
    live = LiveSpeed(SpeedAverages(live_speed_path))
    thinking = ThinkingStore(thinking_path)

    def _persist() -> None:
        history.note(e.public_id for e in catalog.entries)
        if local_catalog_path is not None:
            save_local_entries(catalog, local_catalog_path)
        model_cache.clear()

    sidecars = SidecarStore(sidecar_dir or _REPO_ROOT / "data/sidecars")
    ops = OperationStore()
    lifecycle = Lifecycle(catalog, sidecars)
    limits = ContextLimits()

    def _ready(entry: CatalogEntry) -> None:
        limits.start(entry, lifecycle.occupying_pid)
        history.used(entry.public_id)

    manager = Manager(
        catalog, lifecycle, ops,
        on_ready=_ready,
        scan_all=lifecycle.occupying_pids,
    )

    def _default_stop() -> None:
        os.kill(os.getpid(), signal.SIGTERM)

    stop_daemon = on_shutdown or _default_stop

    def _default_restart() -> None:
        spawn_relauncher(os.getpid(), [sys.executable, *sys.argv], os.getcwd())
        psutil.Process(os.getpid()).terminate()

    restart_daemon = on_restart or _default_restart
    log_stale_sidecars(sidecars, catalog)
    cover_running(limits, catalog, lifecycle)
    wrapper_cache: dict[str, tuple[float, list[Wrapper]]] = {}
    model_cache: dict[str, tuple[float, list[DiscoveredModel]]] = {}

    residency = Residency()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        history.note(e.public_id for e in catalog.entries)
        residency.start(
            lambda: [e for e in catalog.entries if lifecycle.is_verified(e)],
            lifecycle.occupying_pid,
        )
        try:
            yield
        finally:
            residency.stop()
            live.averages.save()

    app = FastAPI(title="Vortex", version="0.1.0", lifespan=lifespan)

    @app.get("/")
    def dashboard() -> Response:
        """Operator dashboard shell; JS polls /api/* client-side."""
        return Response(content=UI_PAGE, media_type="text/html")

    @app.get("/v1/models")
    def list_v1_models() -> dict:
        ready = manager.client_ready()
        data = []
        for e in ready:
            item: dict[str, object] = {
                "id": e.public_id,
                "object": "model",
                "owned_by": e.runtime,
            }
            item.update(describe_model(e))
            data.append(item)
        return {"object": "list", "data": data}

    @app.post("/v1/chat/completions")
    async def chat_completions(request: Request) -> Response:
        try:
            body = await request.json()
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JSONResponse(
                status_code=400,
                content={"error": {"message": "invalid JSON body",
                                   "type": "invalid_request_error"}},
            )
        if not isinstance(body, dict):
            return JSONResponse(
                status_code=400,
                content={"error": {"message": "body must be a JSON object",
                                   "type": "invalid_request_error"}},
            )
        model = body.get("model")
        stream = bool(body.get("stream", False))

        if model == "auto":
            ready = [e for e in manager.client_ready() if ops.active_for(e.public_id) is None]
            if ready:
                occupants = manager.occupants()
                candidates = [
                    e
                    for e in ready
                    if residency.view(e, occupants.get(e.public_id, SCAN_UNKNOWN)) is not False
                ]
            else:
                candidates = []
            if not candidates:
                return failure(503, "no_model_loaded", "No model is loaded in Vortex.", "no_model_loaded")
            random.shuffle(candidates)

            last_http_error: tuple[int, bytes, str] | None = None

            async def _try_candidate(
                entry: CatalogEntry,
                stream_flag: bool,
                request_body: dict[str, object],
            ) -> Response | tuple[int, bytes, str] | str | None:
                forwarded = {**with_thinking(request_body, thinking.is_on(entry.public_id, entry.engine)), "model": entry.upstream_alias or entry.public_id}
                if stream_flag:
                    client = MeteredClient(live.begin(entry.public_id))
                    try:
                        upstream_request = client.build_request(
                            "POST", entry.chat_endpoint, json=forwarded
                        )
                        upstream = await client.send(upstream_request, stream=True)
                    except httpx.ReadTimeout:
                        await client.aclose()
                        return failure(504, "model_too_slow", "The model took too long to answer.", "upstream read timeout")
                    except httpx.RequestError:
                        await client.aclose()
                        return None
                    if upstream.status_code != 200:
                        try:
                            await upstream.aread()
                        except httpx.ReadTimeout:
                            return failure(504, "model_too_slow", "The model took too long to answer.", "upstream read timeout")
                        except httpx.RequestError:
                            return None
                        finally:
                            await upstream.aclose()
                            await client.aclose()
                        return (upstream.status_code, upstream.content, upstream.headers.get("content-type", "application/json"))

                    history.used(entry.public_id)

                    async def passthrough() -> AsyncIterator[bytes]:
                        try:
                            async for chunk in upstream.aiter_bytes():
                                client.meter.feed(chunk)
                                yield chunk
                        finally:
                            await upstream.aclose()
                            await client.aclose()

                    return StreamingResponse(
                        passthrough(),
                        media_type="text/event-stream",
                        headers={
                            "Cache-Control": "no-cache",
                            "X-Accel-Buffering": "no",
                            "X-Vortex-Model": entry.public_id,
                        },
                    )
                else:
                    async with MeteredClient(live.begin(entry.public_id)) as client:
                        try:
                            upstream = await client.post(
                                entry.chat_endpoint,
                                json=forwarded,
                                headers={"Content-Type": "application/json"},
                            )
                        except httpx.ReadTimeout:
                            return failure(504, "model_too_slow", "The model took too long to answer.", "upstream read timeout")
                        except httpx.RequestError:
                            return None
                        client.meter.whole(upstream.content)
                    if upstream.status_code != 200:
                        return (upstream.status_code, upstream.content, upstream.headers.get("content-type", "application/json"))
                    try:
                        response_data: object = json.loads(upstream.content)
                    except (json.JSONDecodeError, UnicodeDecodeError):
                        response_data = None
                    if not isinstance(response_data, dict):
                        return "blank"
                    problem = clean_answer(response_data)
                    if problem is not None:
                        return problem
                    history.used(entry.public_id)
                    response_data["model"] = entry.public_id
                    return Response(
                        content=json.dumps(response_data).encode("utf-8"),
                        status_code=200,
                        media_type=upstream.headers.get("content-type", "application/json"),
                        headers={"X-Vortex-Model": entry.public_id},
                    )

            no_answer = False
            for candidate_entry in candidates:
                result = await _try_candidate(candidate_entry, stream, body)
                if isinstance(result, tuple):
                    last_http_error = result
                elif result == "cut_off":
                    return failure(502, "no_answer", "The model reached the length limit before it answered. Raise max_tokens.", "no answer before the length limit")
                elif isinstance(result, str):
                    no_answer = True
                elif result is not None:
                    return result
            if last_http_error is not None:
                return Response(content=last_http_error[1], status_code=last_http_error[0], media_type=last_http_error[2])
            if no_answer:
                return failure(502, "no_answer", "The model gave an empty answer.", "no answer from any loaded model")
            return failure(502, "model_failed", "No loaded model could be reached.", "all loaded models failed")

        entry = catalog.by_public_id(model) if model else None
        if entry is None or manager.entry_state(entry, ops.active_for(entry.public_id)) != "ready":
            return failure(404, "model_not_available", f"Model {model!r} is not available: it is not loaded in Vortex.", f"model {model!r} is not loaded")
        identity_header = request.headers.get("X-Vortex-Model-Identity")
        if identity_header is not None:
            expected = describe_model(entry)["identity"]
            if identity_header != expected:
                return failure(409, "model_changed", "The loaded model is not the one asked for.", "model_changed")
        # The client addresses the model by its public_id; the runtime knows it
        # by its own upstream_alias. Remap before forwarding (both paths).
        forwarded = {**with_thinking(body, thinking.is_on(entry.public_id, entry.engine)), "model": entry.upstream_alias or entry.public_id}

        if stream:
            # Open the upstream and inspect its status BEFORE returning a 200
            # event-stream: an upstream rejection (404/503) must reach the client
            # as that status, not as a successful-looking SSE body.
            client = MeteredClient(live.begin(entry.public_id))
            try:
                upstream_request = client.build_request(
                    "POST", entry.chat_endpoint, json=forwarded
                )
                upstream = await client.send(upstream_request, stream=True)
            except httpx.RequestError as exc:
                await client.aclose()
                return failure(502, "model_failed", "The model could not be reached.", f"upstream connection failed: {exc}")
            if upstream.status_code != 200:
                try:
                    await upstream.aread()
                except httpx.RequestError as exc:
                    return failure(502, "model_failed", "The model stopped while replying.", f"upstream connection failed: {exc}")
                finally:
                    await upstream.aclose()
                    await client.aclose()
                content, status = upstream.content, upstream.status_code
                media = upstream.headers.get("content-type", "application/json")
                return Response(content=content, status_code=status, media_type=media)

            history.used(entry.public_id)

            async def passthrough() -> AsyncIterator[bytes]:
                try:
                    async for chunk in upstream.aiter_bytes():
                        client.meter.feed(chunk)
                        yield chunk
                finally:
                    await upstream.aclose()
                    await client.aclose()

            return StreamingResponse(
                passthrough(),
                media_type="text/event-stream",
                headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
            )

        try:
            async with MeteredClient(live.begin(entry.public_id)) as client:
                upstream = await client.post(entry.chat_endpoint, json=forwarded, headers={"Content-Type": "application/json"})
                client.meter.whole(upstream.content)
        except httpx.RequestError as exc:
            return failure(502, "model_failed", "The model could not be reached.", f"upstream connection failed: {exc}")
        if upstream.status_code == 200:
            history.used(entry.public_id)
        return Response(
            content=upstream.content,
            status_code=upstream.status_code,
            media_type=upstream.headers.get("content-type", "application/json"),
        )

    register_thinking_routes(app, catalog, thinking)

    @app.get("/api/catalog")
    def catalog_view() -> dict:
        active_by_id = {e.public_id: ops.active_for(e.public_id) for e in catalog.entries}
        entries = list(catalog.entries)
        occupants = manager.occupants()
        rows: list[dict[str, object]] = []
        for e in entries:
            occupant = occupants.get(e.public_id, SCAN_UNKNOWN)
            ctx_size, ctx_source = limits.view(e, occupant)
            rows.append({
                **e.model_dump(),
                "ctx_size": ctx_size,
                "ctx_source": ctx_source,
                "in_memory": residency.view(e, occupant),
                **history.view(e.public_id),
                "thinking": thinking.is_on(e.public_id, e.engine),
                "state": manager.entry_state(e, active_by_id.get(e.public_id), occupants),
                "publisher": e.publisher or publisher_for(
                    [p for p in (e.source_path, *e.launch_command) if p], e.upstream_alias
                ),
                "port_pid": as_pid(occupant),
            })
        return {
            "rejected": [{"public_id": r.public_id, "reason": r.reason} for r in catalog.rejected],
            "entries": rows,
        }

    @app.get("/api/status")
    def status_view() -> dict:
        occupants = manager.occupants()
        return {
            "ram_used_gb": round(estimate_ram_used_gb(), 1),
            "ram_total_gb": round(estimate_ram_total_gb(), 1),
            "ram_source": ram_used_source(),
            "loadable_gb": round(loadable_gb(), 1),
            "loaded": [
                {
                    "id": e.public_id,
                    "runtime": e.runtime,
                    "engine": e.engine,
                    "port": e.port,
                    "ram_estimate_gb": e.ram_estimate_gb,
                    "rss_gb": round(
                        model_rss_gb(as_pid(occupants.get(e.public_id))), 1
                    ),
                }
                for e in manager.all_ready(occupants)
            ],
        }

    @app.post("/api/models/{public_id}/load", status_code=202)
    def load(public_id: str) -> dict:
        try:
            return manager.load(public_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except BusyError as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": str(exc),
                    "busy": True,
                    "operation": exc.operation,
                    "active_kind": exc.kind,
                    "active_model": exc.public_id,
                },
            ) from exc
        except MemoryConflict as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": str(exc),
                    "required_gb": exc.required_gb,
                    "eviction_candidates": exc.candidates,
                },
            ) from exc
        except PortConflictError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.post("/api/models/{public_id}/unload", status_code=202)
    def unload(public_id: str) -> dict:
        try:
            return manager.unload(public_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except BusyError as exc:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": str(exc),
                    "busy": True,
                    "operation": exc.operation,
                    "active_kind": exc.kind,
                    "active_model": exc.public_id,
                },
            ) from exc

    @app.get("/api/operations/{op_id}")
    def operation(op_id: str) -> dict:
        snapshot = ops.snapshot(op_id)
        if snapshot is None:
            raise HTTPException(status_code=404, detail="unknown operation")
        return snapshot

    @app.post("/api/shutdown")
    def shutdown() -> Response:
        # Stopping while a load/unload is in flight can strand a half-started
        # runtime: the terminate loop cannot see an entry whose operation has
        # not settled, and the daemon exits anyway. Restart already refuses
        # this (409); stop behaves the same way.
        active = ops.active()
        if active is not None:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": f"{active.kind} for {active.public_id!r} is in progress",
                    "busy": True,
                    "operation": active.id,
                },
            )
        unloaded: list[str] = []
        for entry in manager.all_ready():
            if lifecycle.terminate(entry):
                unloaded.append(entry.public_id)
        return JSONResponse(
            {"stopping": True, "unloaded": unloaded},
            background=BackgroundTask(stop_daemon),
        )

    @app.post("/api/restart")
    def restart(force: bool = False) -> Response:
        active = ops.active()
        if active is not None and not force:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": f"{active.kind} for {active.public_id!r} is in progress",
                    "busy": True,
                    "operation": active.id,
                },
            )
        unloaded: list[str] = []
        if active is not None and force:
            ops.update(active.id, state="error", phase="failed", message="aborted by forced restart")
            stuck_entry = catalog.by_public_id(active.public_id)
            if stuck_entry is not None and lifecycle.terminate(stuck_entry):
                unloaded.append(active.public_id)
        for entry in manager.all_ready():
            if entry.public_id not in unloaded and lifecycle.terminate(entry):
                unloaded.append(entry.public_id)
        payload: dict[str, object] = {"restarting": True, "unloaded": unloaded}
        if force:
            payload["forced"] = True
        return JSONResponse(
            payload,
            background=BackgroundTask(restart_daemon),
        )

    def _get_wrappers() -> list[Wrapper]:
        now = time.time()
        cached = wrapper_cache.get("default")
        if cached is not None and now - cached[0] <= 60.0:
            return cached[1]
        findings = wrapper_discovery(catalog_entries=catalog.entries)
        wrapper_cache["default"] = (now, findings)
        return findings

    @app.get("/api/engine-wrappers")
    def engine_wrappers() -> dict:
        wrappers = [dict(w) for w in _get_wrappers() if w.installed]
        return {"wrappers": wrappers}

    @app.post("/api/engine-wrappers/discover")
    def engine_wrappers_discover() -> dict:
        wrapper_cache.clear()
        findings = wrapper_discovery(catalog_entries=catalog.entries)
        wrapper_cache["default"] = (time.time(), findings)
        wrappers = [dict(w) for w in findings if w.installed]
        newly_found = [w.name for w in findings if w.installed and not w.in_catalog]
        return {"wrappers": wrappers, "newly_found": newly_found}

    def _get_models() -> list:
        now = time.time()
        cached = model_cache.get("default")
        if cached is not None and now - cached[0] <= 60.0:
            return cached[1]
        findings = model_discovery(catalog_entries=catalog.entries)
        model_cache["default"] = (now, findings)
        return findings

    @app.get("/api/discovered-models")
    def discovered_models() -> dict:
        return {"models": [dict(m) for m in _get_models()]}

    @app.post("/api/discovered-models/discover")
    def discovered_models_discover() -> dict:
        model_cache.clear()
        findings = model_discovery(catalog_entries=catalog.entries)
        model_cache["default"] = (time.time(), findings)
        models = [dict(m) for m in findings]
        newly_found = [m.key for m in findings if not m.in_catalog]
        return {"models": models, "newly_found": newly_found}

    def _fresh_models() -> list:
        model_cache.clear()
        return _get_models()

    register_catalog_routes(app, catalog, lifecycle, ops, _fresh_models, _persist)
    register_speed_routes(
        app, catalog, manager, ops, speed_results_path or _REPO_ROOT / "data/speed-results.json"
    )
    register_live_routes(app, catalog, live, lambda: {e.public_id for e in manager.client_ready()})
    register_engine_routes(app, manager, engine_updates or EngineUpdates(engine_users(manager)))

    return app
