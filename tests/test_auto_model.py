"""AC-103 through AC-110: automatic model selection for model="auto"."""

from __future__ import annotations

import json
import socket
import threading
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from vortex.app import build_app
from vortex.catalog import Catalog, CatalogEntry
from vortex.manager import Manager
from vortex.operations import OperationStore
from vortex.residency import Residency


class _RealChatServer:
    """Real loopback HTTP server for chat completion tests."""

    def __init__(
        self,
        *,
        status: int = 200,
        error_payload: dict[str, object] | None = None,
    ) -> None:
        self.status = status
        self.error_payload = error_payload or {"detail": "upstream error"}
        self.requests: list[dict[str, object]] = []
        outer = self

        class _Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length) if length else b"{}"
                body = json.loads(raw)
                outer.requests.append(body)
                if outer.status != 200:
                    data = json.dumps(outer.error_payload).encode("utf-8")
                    self.send_response(outer.status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    self.wfile.write(data)
                    return
                if body.get("stream"):
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    for chunk in (
                        b'data: {"choices":[{"delta":{"content":"ok"}}]}\n\n',
                        b"data: [DONE]\n\n",
                    ):
                        self.wfile.write(chunk)
                        self.wfile.flush()
                    return
                data = json.dumps(
                    {"model": body["model"], "choices": [{"message": {"content": "ok"}}]}
                ).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args: object) -> None:  # type: ignore[override]
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._server.daemon_threads = True
        self.port = int(self._server.server_address[1])
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._server.shutdown()
        self._server.server_close()
        self._thread.join(timeout=2)


class _RawTcpServer:
    """Real loopback TCP server that sends raw bytes and optionally stalls or cuts off."""

    def __init__(self, payload: bytes, *, hold: bool = False) -> None:
        self.payload = payload
        self.hold = hold
        self.connections = 0
        self._stop = threading.Event()
        self._release = threading.Event()
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(8)
        self._sock.settimeout(0.1)
        self.port = int(self._sock.getsockname()[1])
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._thread.start()

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                conn, _ = self._sock.accept()
            except TimeoutError:
                continue
            except OSError:
                break
            self.connections += 1
            threading.Thread(target=self._handle, args=(conn,), daemon=True).start()

    def _handle(self, conn: socket.socket) -> None:
        try:
            conn.settimeout(1.0)
            try:
                conn.recv(4096)
            except OSError:
                pass
            if self.payload:
                try:
                    conn.sendall(self.payload)
                except OSError:
                    pass
            if self.hold:
                self._release.wait(timeout=5.0)
        finally:
            conn.close()

    def close(self) -> None:
        self._stop.set()
        self._release.set()
        self._sock.close()
        self._thread.join(timeout=2)


def _closed_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _make_entry(public_id: str, port: int, upstream_alias: str) -> CatalogEntry:
    return CatalogEntry.model_validate(
        {
            "public_id": public_id,
            "display_name": public_id,
            "quant": "Q8",
            "runtime": "splash",
            "engine": "splash",
            "upstream_alias": upstream_alias,
            "launch_command": ["serve", public_id],
            "source_path": f"/private/{public_id}.gguf",
            "port": port,
            "ready_url": f"http://127.0.0.1:{port}/v1/models",
            "chat_endpoint": f"http://127.0.0.1:{port}/v1/chat/completions",
        }
    )


def _setup_gateway(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    entries: list[CatalogEntry],
    ready_entries: list[CatalogEntry],
    *,
    active_ops: dict[str, str] | None = None,
    timeout_override: float | None = None,
    in_memory: dict[str, bool | None] | None = None,
    occupants: dict[str, int] | None = None,
) -> tuple[
    TestClient,
    list[str],
    list[httpx.AsyncClient],
    list[httpx.Response],
]:
    loaded: list[str] = []
    clients: list[httpx.AsyncClient] = []
    responses: list[httpx.Response] = []
    ops_map = active_ops or {}
    occupant_map = occupants or {}

    monkeypatch.setattr(Manager, "client_ready", lambda self: list(ready_entries))
    monkeypatch.setattr(Manager, "occupants", lambda self: dict(occupant_map))
    if in_memory is not None:
        in_mem_map = dict(in_memory)

        def _fake_view(self: Residency, entry: CatalogEntry, pid: object) -> bool | None:
            if entry.public_id in occupant_map:
                assert pid == occupant_map[entry.public_id]
            return in_mem_map.get(entry.public_id)

        monkeypatch.setattr(Residency, "view", _fake_view)
    monkeypatch.setattr(
        Manager,
        "entry_state",
        lambda self, entry, *a, **kw: "ready" if entry in ready_entries else "unloaded",
    )
    monkeypatch.setattr(
        Manager,
        "load",
        lambda self, public_id: loaded.append(public_id) or {"status": "loading"},
    )
    monkeypatch.setattr(
        Manager,
        "unload",
        lambda self, public_id: loaded.append(f"unload:{public_id}") or {"status": "unloaded"},
    )
    monkeypatch.setattr(
        OperationStore,
        "active_for",
        lambda self, public_id: ops_map.get(public_id),
    )

    real_async_client = httpx.AsyncClient

    class _TrackedAsyncClient(real_async_client):  # type: ignore[valid-type, misc]
        def __init__(self, *args: object, **kwargs: object) -> None:
            if timeout_override is not None:
                kwargs["timeout"] = httpx.Timeout(timeout_override)
            super().__init__(*args, **kwargs)
            clients.append(self)

        async def send(
            self, request: httpx.Request, *args: object, **kwargs: object
        ) -> httpx.Response:
            resp = await super().send(request, *args, **kwargs)
            responses.append(resp)
            return resp

    monkeypatch.setattr(httpx, "AsyncClient", _TrackedAsyncClient)
    app = build_app(catalog=Catalog(entries=entries), sidecar_dir=tmp_path)
    return TestClient(app), loaded, clients, responses


def _assert_all_closed(
    clients: list[httpx.AsyncClient],
    responses: list[httpx.Response],
    *,
    expect_clients: bool = True,
) -> None:
    if expect_clients:
        assert clients
    assert all(c.is_closed for c in clients), "an httpx.AsyncClient was left open"
    assert all(r.is_closed for r in responses), "an upstream httpx.Response was left open"


def _last_used_by_id(client: TestClient) -> dict[str, object]:
    rows = client.get("/api/catalog").json()["entries"]
    return {r["public_id"]: r["last_used"] for r in rows}


def _close_all(servers: list[Callable[[], None]]) -> None:
    for closer in servers:
        closer()


def test_auto_picks_single_loaded_model_non_streaming(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-103, AC-106, AC-109: single loaded model answers non-streaming auto request over TCP."""
    s1 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        client, loaded, clients, responses = _setup_gateway(tmp_path, monkeypatch, [e1], [e1])

        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
        )

        assert resp.status_code == 200
        assert resp.headers["X-Vortex-Model"] == "m1"
        assert resp.json()["model"] == "m1"
        assert len(s1.requests) == 1
        assert s1.requests[0]["model"] == "upstream/m1"
        assert _last_used_by_id(client)["m1"] is not None
        assert not loaded
        _assert_all_closed(clients, responses)
    finally:
        s1.close()


def test_auto_picks_single_loaded_model_streaming(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-103, AC-106, AC-109: single loaded model answers streaming auto request over TCP."""
    s1 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        client, loaded, clients, responses = _setup_gateway(tmp_path, monkeypatch, [e1], [e1])

        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "stream": True, "messages": [{"role": "user", "content": "hi"}]},
        )

        assert resp.status_code == 200
        assert resp.headers["X-Vortex-Model"] == "m1"
        assert "data: [DONE]" in resp.text
        assert len(s1.requests) == 1
        assert s1.requests[0]["model"] == "upstream/m1"
        assert _last_used_by_id(client)["m1"] is not None
        assert not loaded
        _assert_all_closed(clients, responses)
    finally:
        s1.close()


def test_auto_picks_randomly_among_several_loaded_models(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-103, AC-106, AC-109: several loaded models are chosen at random and reported accurately."""
    s1 = _RealChatServer()
    s2 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        e2 = _make_entry("m2", s2.port, "upstream/m2")
        client, _, clients, responses = _setup_gateway(
            tmp_path, monkeypatch, [e1, e2], [e1, e2]
        )

        seen_models: set[str] = set()
        for _ in range(30):
            resp = client.post(
                "/v1/chat/completions",
                json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
            )
            assert resp.status_code == 200
            chosen = resp.headers["X-Vortex-Model"]
            assert chosen in {"m1", "m2"}
            assert resp.json()["model"] == chosen
            seen_models.add(chosen)

        assert seen_models == {"m1", "m2"}
        assert len(s1.requests) + len(s2.requests) == 30
        assert all(r["model"] == "upstream/m1" for r in s1.requests)
        assert all(r["model"] == "upstream/m2" for r in s2.requests)
        _assert_all_closed(clients, responses)
    finally:
        _close_all([s1.close, s2.close])


def test_auto_returns_503_when_no_models_loaded_and_never_loads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-104: none loaded returns 503 no_model_loaded without loading or unloading."""
    e1 = _make_entry("m1", _closed_port(), "upstream/m1")
    client, loaded, clients, responses = _setup_gateway(tmp_path, monkeypatch, [e1], [])

    for stream in (False, True):
        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "stream": stream, "messages": []},
        )
        assert resp.status_code == 503
        assert resp.json()["detail"] == "no_model_loaded"
    assert not loaded
    _assert_all_closed(clients, responses, expect_clients=False)
    assert not clients


def test_auto_skips_models_with_active_operation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-109: models with an active load/unload op are excluded from auto selection."""
    s1 = _RealChatServer()
    s2 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        e2 = _make_entry("m2", s2.port, "upstream/m2")
        monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)

        client, _, clients, responses = _setup_gateway(
            tmp_path, monkeypatch, [e1, e2], [e1, e2], active_ops={"m1": "op-unload-1"}
        )
        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
        )
        assert resp.status_code == 200
        assert resp.headers["X-Vortex-Model"] == "m2"
        assert not s1.requests
        assert len(s2.requests) == 1
        _assert_all_closed(clients, responses)

        client_only, _, clients_only, responses_only = _setup_gateway(
            tmp_path, monkeypatch, [e1], [e1], active_ops={"m1": "op-unload-1"}
        )
        none_resp = client_only.post(
            "/v1/chat/completions",
            json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
        )
        assert none_resp.status_code == 503
        assert none_resp.json()["detail"] == "no_model_loaded"
        assert not clients_only
        _assert_all_closed(clients_only, responses_only, expect_clients=False)
    finally:
        _close_all([s1.close, s2.close])


def test_auto_skips_dropped_model_and_picks_in_memory_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-110, AC-93: auto skips in_memory=False and picks in_memory=True; exact id still works."""
    s1 = _RealChatServer()
    s2 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        e2 = _make_entry("m2", s2.port, "upstream/m2")
        monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
        client, _, clients, responses = _setup_gateway(
            tmp_path,
            monkeypatch,
            [e1, e2],
            [e1, e2],
            in_memory={"m1": False, "m2": True},
            occupants={"m1": 1001, "m2": 1002},
        )

        for stream in (False, True):
            resp = client.post(
                "/v1/chat/completions",
                json={
                    "model": "auto",
                    "stream": stream,
                    "messages": [{"role": "user", "content": "hi"}],
                },
            )
            assert resp.status_code == 200
            assert resp.headers["X-Vortex-Model"] == "m2"
        assert not s1.requests
        assert len(s2.requests) == 2

        exact = client.post(
            "/v1/chat/completions",
            json={"model": "m1", "messages": [{"role": "user", "content": "hi"}]},
        )
        assert exact.status_code == 200
        assert len(s1.requests) == 1
        _assert_all_closed(clients, responses)
    finally:
        _close_all([s1.close, s2.close])


def test_auto_returns_503_when_only_dropped_models_are_loaded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-110, AC-93: only dropped models loaded returns 503 no_model_loaded; exact id still works."""
    s1 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        client, loaded, clients, responses = _setup_gateway(
            tmp_path,
            monkeypatch,
            [e1],
            [e1],
            in_memory={"m1": False},
            occupants={"m1": 1001},
        )

        for stream in (False, True):
            resp = client.post(
                "/v1/chat/completions",
                json={"model": "auto", "stream": stream, "messages": []},
            )
            assert resp.status_code == 503
            assert resp.json()["detail"] == "no_model_loaded"
        assert not s1.requests
        assert not loaded
        assert not clients

        exact = client.post(
            "/v1/chat/completions",
            json={"model": "m1", "messages": [{"role": "user", "content": "hi"}]},
        )
        assert exact.status_code == 200
        assert len(s1.requests) == 1
        _assert_all_closed(clients, responses)
    finally:
        s1.close()


def test_auto_keeps_models_with_null_in_memory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-110: auto keeps models whose in_memory residency is None."""
    s1 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        client, _, clients, responses = _setup_gateway(
            tmp_path,
            monkeypatch,
            [e1],
            [e1],
            in_memory={"m1": None},
            occupants={"m1": 1001},
        )

        for stream in (False, True):
            resp = client.post(
                "/v1/chat/completions",
                json={
                    "model": "auto",
                    "stream": stream,
                    "messages": [{"role": "user", "content": "hi"}],
                },
            )
            assert resp.status_code == 200
            assert resp.headers["X-Vortex-Model"] == "m1"
        assert len(s1.requests) == 2
        _assert_all_closed(clients, responses)
    finally:
        s1.close()


def test_auto_retries_next_model_on_error_non_streaming(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-106, AC-108, AC-109: refused port and 503 fail over to next model (non-stream)."""
    s2 = _RealChatServer(status=503, error_payload={"detail": "busy"})
    s3 = _RealChatServer()
    try:
        e1 = _make_entry("m1", _closed_port(), "upstream/m1")
        e2 = _make_entry("m2", s2.port, "upstream/m2")
        e3 = _make_entry("m3", s3.port, "upstream/m3")
        monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
        client, _, clients, responses = _setup_gateway(
            tmp_path, monkeypatch, [e1, e2, e3], [e1, e2, e3]
        )

        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
        )

        assert resp.status_code == 200
        assert resp.headers["X-Vortex-Model"] == "m3"
        assert resp.json()["model"] == "m3"
        assert len(s2.requests) == 1
        assert len(s3.requests) == 1
        used = _last_used_by_id(client)
        assert used["m1"] is None
        assert used["m2"] is None
        assert used["m3"] is not None
        _assert_all_closed(clients, responses)
    finally:
        _close_all([s2.close, s3.close])


def test_auto_retries_next_model_on_error_streaming(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-106, AC-108, AC-109: refused port and 503 fail over to next model (streaming)."""
    s2 = _RealChatServer(status=503, error_payload={"detail": "busy"})
    s3 = _RealChatServer()
    try:
        e1 = _make_entry("m1", _closed_port(), "upstream/m1")
        e2 = _make_entry("m2", s2.port, "upstream/m2")
        e3 = _make_entry("m3", s3.port, "upstream/m3")
        monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
        client, _, clients, responses = _setup_gateway(
            tmp_path, monkeypatch, [e1, e2, e3], [e1, e2, e3]
        )

        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "stream": True, "messages": [{"role": "user", "content": "hi"}]},
        )

        assert resp.status_code == 200
        assert resp.headers["X-Vortex-Model"] == "m3"
        assert "data: [DONE]" in resp.text
        assert len(s2.requests) == 1
        assert len(s3.requests) == 1
        used = _last_used_by_id(client)
        assert used["m1"] is None
        assert used["m2"] is None
        assert used["m3"] is not None
        _assert_all_closed(clients, responses)
    finally:
        _close_all([s2.close, s3.close])


def test_auto_retries_after_cutoff_error_reply_streaming_and_non_streaming(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-109: cut-off non-200 error reply closes both connections and tries next model."""
    cutoff_bytes = (
        b"HTTP/1.1 503 Service Unavailable\r\n"
        b"Content-Type: application/json\r\n"
        b"Content-Length: 500\r\n"
        b"\r\n"
        b'{"partial":'
    )
    s1 = _RawTcpServer(cutoff_bytes, hold=False)
    s2 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        e2 = _make_entry("m2", s2.port, "upstream/m2")
        monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
        client, _, clients, responses = _setup_gateway(
            tmp_path, monkeypatch, [e1, e2], [e1, e2]
        )

        for stream in (False, True):
            resp = client.post(
                "/v1/chat/completions",
                json={
                    "model": "auto",
                    "stream": stream,
                    "messages": [{"role": "user", "content": "hi"}],
                },
            )
            assert resp.status_code == 200
            assert resp.headers["X-Vortex-Model"] == "m2"
            if stream:
                assert "data: [DONE]" in resp.text
            else:
                assert resp.json()["model"] == "m2"

        assert s1.connections == 2
        assert len(s2.requests) == 2
        _assert_all_closed(clients, responses)
    finally:
        _close_all([s1.close, s2.close])


def test_auto_returns_502_when_all_loaded_models_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-108, AC-109: when every loaded model refuses connection, return 502 (both modes)."""
    e1 = _make_entry("m1", _closed_port(), "upstream/m1")
    e2 = _make_entry("m2", _closed_port(), "upstream/m2")
    client, _, clients, responses = _setup_gateway(tmp_path, monkeypatch, [e1, e2], [e1, e2])

    for stream in (False, True):
        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "stream": stream, "messages": [{"role": "user", "content": "hi"}]},
        )
        assert resp.status_code == 502

    assert len(clients) == 4
    _assert_all_closed(clients, responses)


def test_auto_returns_last_http_error_when_all_candidates_fail_non_streaming(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-108, AC-109: return the last upstream HTTP error when every candidate fails (non-stream)."""
    s1 = _RealChatServer(status=503, error_payload={"detail": "first busy"})
    s2 = _RealChatServer(status=429, error_payload={"detail": "rate limited"})
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        e2 = _make_entry("m2", s2.port, "upstream/m2")
        e3 = _make_entry("m3", _closed_port(), "upstream/m3")
        monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
        client, _, clients, responses = _setup_gateway(
            tmp_path, monkeypatch, [e1, e2, e3], [e1, e2, e3]
        )

        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
        )

        assert resp.status_code == 429
        assert resp.json() == {"detail": "rate limited"}
        assert len(s1.requests) == 1
        assert len(s2.requests) == 1
        _assert_all_closed(clients, responses)
    finally:
        _close_all([s1.close, s2.close])


def test_auto_returns_last_http_error_when_all_candidates_fail_streaming(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-108, AC-109: return the last upstream HTTP error when every candidate fails (streaming)."""
    s2 = _RealChatServer(status=503, error_payload={"detail": "second busy"})
    s3 = _RealChatServer(status=500, error_payload={"detail": "third crashed"})
    try:
        e1 = _make_entry("m1", _closed_port(), "upstream/m1")
        e2 = _make_entry("m2", s2.port, "upstream/m2")
        e3 = _make_entry("m3", s3.port, "upstream/m3")
        monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
        client, _, clients, responses = _setup_gateway(
            tmp_path, monkeypatch, [e1, e2, e3], [e1, e2, e3]
        )

        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "stream": True, "messages": [{"role": "user", "content": "hi"}]},
        )

        assert resp.status_code == 500
        assert resp.json() == {"detail": "third crashed"}
        assert len(s2.requests) == 1
        assert len(s3.requests) == 1
        _assert_all_closed(clients, responses)
    finally:
        _close_all([s2.close, s3.close])


def test_auto_returns_504_on_read_timeout_without_retrying_non_streaming(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-108, AC-109: read timeout returns 504 immediately without retrying (non-stream)."""
    s1 = _RawTcpServer(b"", hold=True)
    s2 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        e2 = _make_entry("m2", s2.port, "upstream/m2")
        monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
        client, _, clients, responses = _setup_gateway(
            tmp_path, monkeypatch, [e1, e2], [e1, e2], timeout_override=0.2
        )

        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
        )

        assert resp.status_code == 504
        assert s1.connections == 1
        assert not s2.requests
        _assert_all_closed(clients, responses)
    finally:
        _close_all([s1.close, s2.close])


def test_auto_returns_504_on_read_timeout_without_retrying_streaming(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-108, AC-109: read timeout returns 504 immediately without retrying (streaming)."""
    s1 = _RawTcpServer(b"", hold=True)
    s2 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        e2 = _make_entry("m2", s2.port, "upstream/m2")
        monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
        client, _, clients, responses = _setup_gateway(
            tmp_path, monkeypatch, [e1, e2], [e1, e2], timeout_override=0.2
        )

        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "stream": True, "messages": [{"role": "user", "content": "hi"}]},
        )

        assert resp.status_code == 504
        assert s1.connections == 1
        assert not s2.requests
        _assert_all_closed(clients, responses)
    finally:
        _close_all([s1.close, s2.close])


def test_auto_returns_504_on_read_timeout_reading_streaming_error_body(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-109: read timeout while reading streaming non-200 error body returns 504 without retry."""
    stalled_headers = (
        b"HTTP/1.1 503 Service Unavailable\r\n"
        b"Content-Type: application/json\r\n"
        b"Content-Length: 500\r\n"
        b"\r\n"
    )
    s1 = _RawTcpServer(stalled_headers, hold=True)
    s2 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        e2 = _make_entry("m2", s2.port, "upstream/m2")
        monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
        client, _, clients, responses = _setup_gateway(
            tmp_path, monkeypatch, [e1, e2], [e1, e2], timeout_override=0.2
        )

        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "stream": True, "messages": [{"role": "user", "content": "hi"}]},
        )

        assert resp.status_code == 504
        assert s1.connections == 1
        assert not s2.requests
        _assert_all_closed(clients, responses)
    finally:
        _close_all([s1.close, s2.close])


def test_exact_id_and_identity_unchanged_alongside_auto(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-107: exact model IDs and X-Vortex-Model-Identity work identically."""
    from vortex.model_identity import describe_model

    s1 = _RealChatServer()
    try:
        e1 = _make_entry("m1", s1.port, "upstream/m1")
        client, _, clients, responses = _setup_gateway(tmp_path, monkeypatch, [e1], [e1])
        token = str(describe_model(e1)["identity"])

        bad = client.post(
            "/v1/chat/completions",
            headers={"X-Vortex-Model-Identity": "0" * 64},
            json={"model": "m1", "messages": []},
        )
        assert bad.status_code == 409
        assert bad.json()["detail"] == "model_changed"
        assert not s1.requests

        ok = client.post(
            "/v1/chat/completions",
            headers={"X-Vortex-Model-Identity": token},
            json={"model": "m1", "messages": []},
        )
        assert ok.status_code == 200
        assert s1.requests[-1]["model"] == "upstream/m1"

        missing = client.post(
            "/v1/chat/completions",
            json={"model": "unknown", "messages": []},
        )
        assert missing.status_code == 404
        _assert_all_closed(clients, responses)
    finally:
        s1.close()
