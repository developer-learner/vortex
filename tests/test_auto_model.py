"""AC-103 through AC-107: automatic model selection for model="auto"."""

from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient

from vortex.app import build_app
from vortex.catalog import Catalog, CatalogEntry
from vortex.manager import Manager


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
    tmp_path: object,
    monkeypatch: pytest.MonkeyPatch,
    entries: list[CatalogEntry],
    ready_entries: list[CatalogEntry],
    outcomes: dict[str, list[object]],
) -> tuple[TestClient, list[tuple[str, dict[str, object]]], list[str]]:
    sent: list[tuple[str, dict[str, object]]] = []
    loaded: list[str] = []
    monkeypatch.setattr(Manager, "client_ready", lambda self: list(ready_entries))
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

    async def fake_send(
        self: httpx.AsyncClient, request: httpx.Request, **kwargs: object
    ) -> httpx.Response:
        url = str(request.url)
        body = json.loads(request.content)
        sent.append((url, body))
        queue = outcomes.get(url, [])
        outcome = queue.pop(0) if queue else 200
        if isinstance(outcome, Exception):
            raise outcome
        if isinstance(outcome, tuple):
            status, payload = outcome
            return httpx.Response(status, json=payload, request=request)
        if isinstance(outcome, int) and outcome != 200:
            return httpx.Response(outcome, json={"detail": "upstream error"}, request=request)
        if body.get("stream"):
            sse = b'data: {"choices":[{"delta":{"content":"ok"}}]}\n\ndata: [DONE]\n\n'
            return httpx.Response(
                200,
                content=sse,
                headers={"content-type": "text/event-stream"},
                request=request,
            )
        return httpx.Response(
            200,
            json={"model": body["model"], "choices": [{"message": {"content": "ok"}}]},
            request=request,
        )

    monkeypatch.setattr(httpx.AsyncClient, "send", fake_send)
    app = build_app(catalog=Catalog(entries=entries), sidecar_dir=tmp_path)  # type: ignore[arg-type]
    return TestClient(app), sent, loaded


def test_auto_picks_single_loaded_model_non_streaming(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-103, AC-106: single loaded model answers non-streaming auto request."""
    e1 = _make_entry("m1", 8101, "upstream/m1")
    client, sent, loaded = _setup_gateway(tmp_path, monkeypatch, [e1], [e1], {})

    resp = client.post(
        "/v1/chat/completions",
        json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
    )

    assert resp.status_code == 200
    assert resp.headers["X-Vortex-Model"] == "m1"
    assert resp.json()["model"] == "m1"
    assert len(sent) == 1
    assert sent[0][1]["model"] == "upstream/m1"
    assert not loaded


def test_auto_picks_single_loaded_model_streaming(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-103, AC-106: single loaded model answers streaming auto request."""
    e1 = _make_entry("m1", 8101, "upstream/m1")
    client, sent, loaded = _setup_gateway(tmp_path, monkeypatch, [e1], [e1], {})

    resp = client.post(
        "/v1/chat/completions",
        json={"model": "auto", "stream": True, "messages": [{"role": "user", "content": "hi"}]},
    )

    assert resp.status_code == 200
    assert resp.headers["X-Vortex-Model"] == "m1"
    assert "data: [DONE]" in resp.text
    assert len(sent) == 1
    assert sent[0][1]["model"] == "upstream/m1"
    assert not loaded


def test_auto_picks_randomly_among_several_loaded_models(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-103, AC-106: several loaded models are chosen at random and reported accurately."""
    e1 = _make_entry("m1", 8101, "upstream/m1")
    e2 = _make_entry("m2", 8102, "upstream/m2")
    client, sent, _ = _setup_gateway(tmp_path, monkeypatch, [e1, e2], [e1, e2], {})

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
        expected_upstream = "upstream/m1" if chosen == "m1" else "upstream/m2"
        assert sent[-1][1]["model"] == expected_upstream
        seen_models.add(chosen)

    assert seen_models == {"m1", "m2"}


def test_auto_returns_503_when_no_models_loaded_and_never_loads(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-104: none loaded returns 503 no_model_loaded without loading or unloading."""
    e1 = _make_entry("m1", 8101, "upstream/m1")
    client, sent, loaded = _setup_gateway(tmp_path, monkeypatch, [e1], [], {})

    for stream in (False, True):
        resp = client.post(
            "/v1/chat/completions",
            json={"model": "auto", "stream": stream, "messages": []},
        )
        assert resp.status_code == 503
        assert resp.json()["detail"] == "no_model_loaded"
    assert not sent
    assert not loaded


def test_auto_retries_next_model_on_error_non_streaming(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-105: if first pick fails before answering, try another loaded model (non-stream)."""
    e1 = _make_entry("m1", 8101, "upstream/m1")
    e2 = _make_entry("m2", 8102, "upstream/m2")
    e3 = _make_entry("m3", 8103, "upstream/m3")
    monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
    outcomes: dict[str, list[object]] = {
        e1.chat_endpoint: [httpx.ConnectError("refused")],
        e2.chat_endpoint: [503],
    }
    client, sent, _ = _setup_gateway(tmp_path, monkeypatch, [e1, e2, e3], [e1, e2, e3], outcomes)

    resp = client.post(
        "/v1/chat/completions",
        json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
    )

    assert resp.status_code == 200
    assert resp.headers["X-Vortex-Model"] == "m3"
    assert resp.json()["model"] == "m3"
    assert [u for u, _ in sent] == [e1.chat_endpoint, e2.chat_endpoint, e3.chat_endpoint]


def test_auto_retries_next_model_on_error_streaming(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-105: if first pick fails before stream starts, try another loaded model."""
    e1 = _make_entry("m1", 8101, "upstream/m1")
    e2 = _make_entry("m2", 8102, "upstream/m2")
    e3 = _make_entry("m3", 8103, "upstream/m3")
    monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
    outcomes: dict[str, list[object]] = {
        e1.chat_endpoint: [httpx.ConnectError("refused")],
        e2.chat_endpoint: [503],
    }
    client, sent, _ = _setup_gateway(tmp_path, monkeypatch, [e1, e2, e3], [e1, e2, e3], outcomes)

    resp = client.post(
        "/v1/chat/completions",
        json={"model": "auto", "stream": True, "messages": [{"role": "user", "content": "hi"}]},
    )

    assert resp.status_code == 200
    assert resp.headers["X-Vortex-Model"] == "m3"
    assert "data: [DONE]" in resp.text
    assert [u for u, _ in sent] == [e1.chat_endpoint, e2.chat_endpoint, e3.chat_endpoint]


def test_auto_returns_502_when_all_loaded_models_fail(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-105: when every loaded model fails with transport errors, return 502."""
    e1 = _make_entry("m1", 8101, "upstream/m1")
    e2 = _make_entry("m2", 8102, "upstream/m2")
    outcomes: dict[str, list[object]] = {
        e1.chat_endpoint: [httpx.ConnectError("refused")],
        e2.chat_endpoint: [httpx.ConnectError("refused")],
    }
    client, sent, _ = _setup_gateway(tmp_path, monkeypatch, [e1, e2], [e1, e2], outcomes)

    resp = client.post(
        "/v1/chat/completions",
        json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
    )

    assert resp.status_code == 502
    assert len(sent) == 2


def test_auto_returns_last_http_error_when_all_candidates_fail_non_streaming(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-105: return the last upstream HTTP error when every candidate fails (non-stream)."""
    e1 = _make_entry("m1", 8101, "upstream/m1")
    e2 = _make_entry("m2", 8102, "upstream/m2")
    e3 = _make_entry("m3", 8103, "upstream/m3")
    monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
    outcomes: dict[str, list[object]] = {
        e1.chat_endpoint: [(503, {"detail": "first busy"})],
        e2.chat_endpoint: [(429, {"detail": "rate limited"})],
        e3.chat_endpoint: [httpx.ConnectError("refused")],
    }
    client, sent, _ = _setup_gateway(tmp_path, monkeypatch, [e1, e2, e3], [e1, e2, e3], outcomes)

    resp = client.post(
        "/v1/chat/completions",
        json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
    )

    assert resp.status_code == 429
    assert resp.json() == {"detail": "rate limited"}
    assert [u for u, _ in sent] == [e1.chat_endpoint, e2.chat_endpoint, e3.chat_endpoint]


def test_auto_returns_last_http_error_when_all_candidates_fail_streaming(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-105: return the last upstream HTTP error when every candidate fails (streaming)."""
    e1 = _make_entry("m1", 8101, "upstream/m1")
    e2 = _make_entry("m2", 8102, "upstream/m2")
    e3 = _make_entry("m3", 8103, "upstream/m3")
    monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
    outcomes: dict[str, list[object]] = {
        e1.chat_endpoint: [httpx.ConnectError("refused")],
        e2.chat_endpoint: [(503, {"detail": "second busy"})],
        e3.chat_endpoint: [(500, {"detail": "third crashed"})],
    }
    client, sent, _ = _setup_gateway(tmp_path, monkeypatch, [e1, e2, e3], [e1, e2, e3], outcomes)

    resp = client.post(
        "/v1/chat/completions",
        json={"model": "auto", "stream": True, "messages": [{"role": "user", "content": "hi"}]},
    )

    assert resp.status_code == 500
    assert resp.json() == {"detail": "third crashed"}
    assert [u for u, _ in sent] == [e1.chat_endpoint, e2.chat_endpoint, e3.chat_endpoint]


def test_auto_returns_504_on_read_timeout_without_retrying_non_streaming(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-105: read timeout returns 504 immediately without trying another model (non-stream)."""
    e1 = _make_entry("m1", 8101, "upstream/m1")
    e2 = _make_entry("m2", 8102, "upstream/m2")
    monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
    outcomes: dict[str, list[object]] = {
        e1.chat_endpoint: [httpx.ReadTimeout("timed out")],
    }
    client, sent, _ = _setup_gateway(tmp_path, monkeypatch, [e1, e2], [e1, e2], outcomes)

    resp = client.post(
        "/v1/chat/completions",
        json={"model": "auto", "messages": [{"role": "user", "content": "hi"}]},
    )

    assert resp.status_code == 504
    assert [u for u, _ in sent] == [e1.chat_endpoint]


def test_auto_returns_504_on_read_timeout_without_retrying_streaming(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-105: read timeout returns 504 immediately without trying another model (streaming)."""
    e1 = _make_entry("m1", 8101, "upstream/m1")
    e2 = _make_entry("m2", 8102, "upstream/m2")
    monkeypatch.setattr("vortex.app.random.shuffle", lambda seq: None)
    outcomes: dict[str, list[object]] = {
        e1.chat_endpoint: [httpx.ReadTimeout("timed out")],
    }
    client, sent, _ = _setup_gateway(tmp_path, monkeypatch, [e1, e2], [e1, e2], outcomes)

    resp = client.post(
        "/v1/chat/completions",
        json={"model": "auto", "stream": True, "messages": [{"role": "user", "content": "hi"}]},
    )

    assert resp.status_code == 504
    assert [u for u, _ in sent] == [e1.chat_endpoint]


def test_exact_id_and_identity_unchanged_alongside_auto(
    tmp_path: object, monkeypatch: pytest.MonkeyPatch
) -> None:
    """AC-107: exact model IDs and X-Vortex-Model-Identity work identically."""
    from vortex.model_identity import describe_model

    e1 = _make_entry("m1", 8101, "upstream/m1")
    client, sent, _ = _setup_gateway(tmp_path, monkeypatch, [e1], [e1], {})
    token = str(describe_model(e1)["identity"])

    bad = client.post(
        "/v1/chat/completions",
        headers={"X-Vortex-Model-Identity": "0" * 64},
        json={"model": "m1", "messages": []},
    )
    assert bad.status_code == 409
    assert bad.json()["detail"] == "model_changed"
    assert not sent

    ok = client.post(
        "/v1/chat/completions",
        headers={"X-Vortex-Model-Identity": token},
        json={"model": "m1", "messages": []},
    )
    assert ok.status_code == 200
    assert sent[-1][1]["model"] == "upstream/m1"

    missing = client.post(
        "/v1/chat/completions",
        json={"model": "unknown", "messages": []},
    )
    assert missing.status_code == 404
