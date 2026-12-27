"""FastAPI routes for engine update management."""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

import psutil  # type: ignore[import-untyped]
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

from vortex.engine_updates import EngineBusy, EngineUpdates  # type: ignore[import-untyped]
from vortex.engine_versions import Engine  # type: ignore[import-untyped]
from vortex.manager import Manager  # type: ignore[import-untyped]

__all__ = ["engine_users", "register_engine_routes"]


def _other_programs(folder: str) -> bool:
    """Check if any running process uses the given folder."""
    for proc in psutil.process_iter(["exe", "cmdline"]):
        info = proc.info
        exe = info["exe"]
        cmdline = info["cmdline"]
        first_three = cmdline[:3] if cmdline else []
        candidates: list[str | None] = [exe, *first_three]
        for text in candidates:
            if text is not None and text.startswith(folder):
                return True
    return False


def engine_users(
    manager: Manager,
    others: Callable[[str], bool] = _other_programs,
) -> Callable[[Engine], list[str]]:
    """Return a function that finds users of a given engine."""

    def find_users(engine: Engine) -> list[str]:
        held_ids: set[str] = {
            entry.public_id for entry in manager.occupied_entries()
        }
        active_op = manager.ops.active()
        if active_op is not None:
            held_ids.add(active_op.public_id)

        result: list[str] = []
        for entry in manager.catalog.entries:
            if (
                entry.runtime == engine.runtime
                and entry.public_id in held_ids
            ):
                result.append(entry.display_name or entry.public_id)

        if not result:
            if others(engine.folder):
                return ["another program"]
            return []

        return result

    return find_users


_LOAD_PATTERN = re.compile(r"^/api/models/([^/]+)/load$")


def register_engine_routes(
    app: FastAPI,
    manager: Manager,
    updates: EngineUpdates,
) -> None:
    """Register engine update routes on the application."""

    @app.middleware("http")
    async def engine_update_guard(
        request: Any,
        call_next: Any,
    ) -> Any:
        engine = updates.installing()
        if request.method == "POST" and engine is not None:
            path = request.url.path
            if path in ("/api/restart", "/api/shutdown"):
                return JSONResponse(
                    status_code=409,
                    content={
                        "detail": {
                            "message": f"{engine.title} is being updated",
                            "busy": True,
                        },
                    },
                )
            match = _LOAD_PATTERN.match(path)
            if match is not None:
                model_id = match.group(1)
                catalog_entry = manager.catalog.by_public_id(model_id)
                if catalog_entry is not None and catalog_entry.runtime == engine.runtime:
                    return JSONResponse(
                        status_code=409,
                        content={
                            "detail": {
                                "message": f"{engine.title} is being updated",
                                "busy": True,
                            },
                        },
                    )
        return await call_next(request)

    @app.get("/api/engine-updates")
    def get_engine_updates() -> dict:
        return updates.view()

    @app.post("/api/engine-updates/scan", status_code=202)
    def scan_engine_updates() -> dict:
        try:
            updates.scan()
        except EngineBusy as exc:
            raise HTTPException(
                status_code=409,
                detail={"message": str(exc), "busy": True},
            ) from exc
        return updates.view()

    @app.post("/api/engine-updates/run", status_code=202)
    def run_engine_updates(body: dict) -> dict:
        names = body.get("engines")
        if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
            raise HTTPException(
                status_code=400,
                detail={"message": "engines must be a list of names"},
            )
        try:
            updates.start(names)
        except EngineBusy as exc:
            raise HTTPException(
                status_code=409,
                detail={"message": str(exc), "busy": True},
            ) from exc
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail={"message": str(exc)},
            ) from exc
        return updates.view()

    @app.post("/api/engine-updates/cancel")
    def cancel_engine_updates() -> dict:
        updates.cancel()
        return updates.view()