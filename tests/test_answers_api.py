"""AC-111 to AC-114 over real connections, through POST /v1/chat/completions."""

from __future__ import annotations

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from vortex.app import build_app
from vortex.catalog import Catalog, CatalogEntry
from vortex.manager import Manager

URL = "/v1/chat/completions"
ASK = [{"role": "user", "content": "hi"}]


def _reply(content: str | None, finish: str = "stop") -> bytes:
    message = {"role": "assistant", "content": content}
    return json.dumps({"model": "up", "choices": [{"message": message, "finish_reason": finish}]}).encode()


class _Model:
    """A real model server on loopback that gives one fixed reply."""

    def __init__(self, body: bytes, status: int = 200, cut: bool = False, wait: float = 0.0) -> None:
        self.asked = 0
        outer = self
        self._hold = threading.Event()

        class _Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                self.rfile.read(int(self.headers.get("Content-Length", "0")))
                outer.asked += 1
                if wait:
                    outer._hold.wait(wait)
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body) + (400 if cut else 0)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args: object) -> None:  # type: ignore[override]
                pass

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
        self._server.daemon_threads = True
        self.port = int(self._server.server_address[1])
        threading.Thread(target=self._server.serve_forever, daemon=True).start()

    def close(self) -> None:
        self._hold.set()
        self._server.shutdown()
        self._server.server_close()


class _Gateway:
    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self._tmp, self._patch = tmp_path, monkeypatch
        self._models: list[_Model] = []
        self.clients: list[httpx.AsyncClient] = []

    def start(self, *models: _Model, timeout: float = 20.0) -> TestClient:
        """Models m1, m2, ... all loaded, asked in that order."""
        self._models = list(models)
        entries = [self._entry(f"m{i}", m.port) for i, m in enumerate(models, 1)]
        self._patch.setattr("vortex.app.random.shuffle", lambda seq: None)
        self._patch.setattr(Manager, "client_ready", lambda s: list(entries))
        self._patch.setattr(Manager, "occupants", lambda s: {})
        self._patch.setattr(
            Manager, "entry_state", lambda s, e, *a, **k: "ready" if e in entries else "unloaded"
        )
        real, opened = httpx.AsyncClient, self.clients

        class _Tracked(real):  # type: ignore[valid-type, misc]
            def __init__(self, *args: object, **kwargs: object) -> None:
                kwargs["timeout"] = httpx.Timeout(timeout)
                super().__init__(*args, **kwargs)
                opened.append(self)

        self._patch.setattr(httpx, "AsyncClient", _Tracked)
        catalog = Catalog(entries=entries or [self._entry("m1", 9)])
        return TestClient(build_app(catalog=catalog, sidecar_dir=self._tmp))

    @staticmethod
    def _entry(public_id: str, port: int) -> CatalogEntry:
        base = f"http://127.0.0.1:{port}/v1"
        return CatalogEntry.model_validate({
            "public_id": public_id, "display_name": public_id, "quant": "Q8", "runtime": "splash",
            "engine": "splash", "upstream_alias": f"up/{public_id}", "launch_command": ["serve"],
            "source_path": f"/private/{public_id}", "port": port, "ready_url": f"{base}/models",
            "chat_endpoint": f"{base}/chat/completions",
        })

    def close(self) -> None:
        for model in self._models:
            model.close()


@pytest.fixture
def gateway(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[_Gateway]:
    made = _Gateway(tmp_path, monkeypatch)
    yield made
    made.close()


def _used(client: TestClient) -> set[str]:
    rows = client.get("/api/catalog").json()["entries"]
    return {row["public_id"] for row in rows if row["last_used"]}


def _error(resp: httpx.Response, status: int, code: str) -> str:
    assert resp.status_code == status
    error = resp.json()["error"]
    assert (error["code"], error["type"]) == (code, "vortex_error")
    assert error["message"]
    return str(error["message"])


def test_auto_takes_the_thinking_out_of_the_answer(gateway: _Gateway) -> None:
    """AC-111"""
    client = gateway.start(_Model(_reply("<think>secret</think>\nblue")))
    resp = client.post(URL, json={"model": "auto", "messages": ASK})
    assert resp.status_code == 200
    assert resp.json()["choices"][0]["message"]["content"] == "blue"
    assert resp.json()["model"] == "m1"


@pytest.mark.parametrize("empty", [_reply(None), _reply("<think>only this</think>"), b"not json", b"[]"])
def test_auto_asks_the_next_model_when_one_gives_no_answer(gateway: _Gateway, empty: bytes) -> None:
    """AC-112"""
    first, second = _Model(empty), _Model(_reply("blue"))
    client = gateway.start(first, second)
    resp = client.post(URL, json={"model": "auto", "messages": ASK})
    assert resp.status_code == 200
    assert resp.headers["X-Vortex-Model"] == "m2"
    assert (first.asked, second.asked) == (1, 1)
    assert _used(client) == {"m2"}


def test_auto_says_so_when_no_model_gives_an_answer(gateway: _Gateway) -> None:
    """AC-112, AC-113"""
    client = gateway.start(_Model(_reply("")), _Model(_reply(" ")))
    _error(client.post(URL, json={"model": "auto", "messages": ASK}), 502, "no_answer")
    assert _used(client) == set()
    assert all(c.is_closed for c in gateway.clients)


def test_auto_does_not_ask_again_when_the_length_limit_left_no_answer(gateway: _Gateway) -> None:
    """AC-112, AC-113"""
    second = _Model(_reply("blue"))
    client = gateway.start(_Model(_reply(None, "length")), second)
    resp = client.post(URL, json={"model": "auto", "max_tokens": 15, "messages": ASK})
    assert "max_tokens" in _error(resp, 502, "no_answer")
    assert second.asked == 0


def test_a_refusal_with_a_status_is_told_before_a_missing_answer(gateway: _Gateway) -> None:
    """AC-108, AC-112"""
    client = gateway.start(_Model(b'{"detail": "too long"}', 400), _Model(_reply("")))
    resp = client.post(URL, json={"model": "auto", "messages": ASK})
    assert (resp.status_code, resp.json()) == (400, {"detail": "too long"})


def test_nothing_loaded_has_the_common_shape(gateway: _Gateway) -> None:
    """AC-113"""
    resp = gateway.start().post(URL, json={"model": "auto", "messages": ASK})
    _error(resp, 503, "no_model_loaded")
    assert resp.json()["detail"] == "no_model_loaded"


def test_a_model_that_drops_every_connection_has_the_common_shape(gateway: _Gateway) -> None:
    """AC-113"""
    client = gateway.start(_Model(b"part", cut=True))
    resp = client.post(URL, json={"model": "auto", "messages": ASK})
    _error(resp, 502, "model_failed")
    assert resp.json()["detail"] == "all loaded models failed"


@pytest.mark.parametrize("stream", [False, True])
def test_a_slow_model_has_the_common_shape(gateway: _Gateway, stream: bool) -> None:
    """AC-108, AC-113"""
    second = _Model(_reply("blue"))
    client = gateway.start(_Model(_reply("late"), wait=5.0), second, timeout=0.3)
    resp = client.post(URL, json={"model": "auto", "stream": stream, "messages": ASK})
    _error(resp, 504, "model_too_slow")
    assert second.asked == 0
    assert all(c.is_closed for c in gateway.clients)


@pytest.mark.parametrize("stream", [False, True])
def test_a_named_model_that_is_not_loaded_is_never_replaced(gateway: _Gateway, stream: bool) -> None:
    """AC-114"""
    other = _Model(_reply("blue"))
    client = gateway.start(other)
    resp = client.post(URL, json={"model": "special", "stream": stream, "messages": ASK})
    assert "special" in _error(resp, 404, "model_not_available")
    assert resp.json()["detail"] == "model 'special' is not loaded"
    assert other.asked == 0


def test_a_named_model_that_changed_has_the_common_shape(gateway: _Gateway) -> None:
    """AC-114"""
    client = gateway.start(_Model(_reply("blue")))
    resp = client.post(
        URL, headers={"X-Vortex-Model-Identity": "0" * 64}, json={"model": "m1", "messages": ASK}
    )
    _error(resp, 409, "model_changed")
    assert resp.json()["detail"] == "model_changed"


@pytest.mark.parametrize("stream", [False, True])
def test_a_named_model_that_fails_midway_is_reported_and_closed(gateway: _Gateway, stream: bool) -> None:
    """AC-114"""
    client = gateway.start(_Model(b"part", 500, cut=True))
    resp = client.post(URL, json={"model": "m1", "stream": stream, "messages": ASK})
    _error(resp, 502, "model_failed")
    assert all(c.is_closed for c in gateway.clients)


def test_a_named_models_own_reply_is_passed_on_untouched(gateway: _Gateway) -> None:
    """AC-111, AC-114"""
    raw = _reply("<think>kept</think>")
    client = gateway.start(_Model(raw))
    assert client.post(URL, json={"model": "m1", "messages": ASK}).content == raw
    assert client.post(URL, json={"model": "auto", "messages": ASK}).status_code == 502


@pytest.mark.parametrize("body", [b"{not json", b"[1, 2]"])
def test_a_malformed_request_keeps_its_own_error(gateway: _Gateway, body: bytes) -> None:
    """AC-115"""
    resp = gateway.start().post(URL, content=body)
    assert resp.status_code == 400
    assert set(resp.json()) == {"error"}
    assert resp.json()["error"]["type"] == "invalid_request_error"
