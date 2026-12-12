"""AC-62 through AC-65: select a specific model through the Vortex gateway."""

import httpx
import pytest
from fastapi.testclient import TestClient

from vortex.app import build_app
from vortex.catalog import Catalog, CatalogEntry
from vortex.manager import Manager


@pytest.fixture
def gateway(tmp_path, monkeypatch):
    entry = CatalogEntry.model_validate(
        {
            "public_id": "chosen",
            "display_name": "Qwen",
            "quant": "Q8",
            "runtime": "splash",
            "engine": "splash",
            "upstream_alias": "local/q",
            "launch_command": ["serve", "q"],
            "source_path": "/private/q.gguf",
            "port": 8101,
            "ready_url": "http://127.0.0.1:8101/v1/models",
            "chat_endpoint": "http://127.0.0.1:8101/v1/chat/completions",
        }
    )
    monkeypatch.setattr(Manager, "client_ready", lambda self: [entry])
    monkeypatch.setattr(Manager, "entry_state", lambda self, *a, **kw: "ready")
    sent = []
    original = httpx.AsyncClient.send

    async def capture(self, request, **kwargs):
        if str(request.url) == entry.chat_endpoint:
            sent.append(request)
            return httpx.Response(200, json={"model": "local/q", "choices": []}, request=request)
        return await original(self, request, **kwargs)

    monkeypatch.setattr(httpx.AsyncClient, "send", capture)
    app = build_app(catalog=Catalog(entries=[entry]), sidecar_dir=tmp_path)
    return TestClient(app), sent, entry


def test_visible_model_details(gateway):
    """AC-62."""
    from vortex.model_identity import describe_model

    client, _, entry = gateway
    rows = client.get("/v1/models").json()["data"]
    assert rows == [
        {
            "id": "chosen",
            "object": "model",
            "owned_by": "splash",
            "display_name": "Qwen",
            "engine": "splash",
            "runtime": "splash",
            "quant": "Q8",
            "identity": describe_model(entry)["identity"],
        }
    ]


def test_changed_selection_never_reaches_runtime(gateway):
    """AC-63."""
    client, sent, _ = gateway
    for stream in (False, True):
        for stale in ("0" * 64, ""):
            reply = client.post(
                "/v1/chat/completions",
                headers={"X-Vortex-Model-Identity": stale},
                json={"model": "chosen", "stream": stream, "messages": []},
            )
            assert reply.status_code == 409
            assert reply.json()["detail"] == "model_changed"
            assert not sent


def test_matching_selection_preserves_routing(gateway):
    """AC-64."""
    import json

    client, sent, _ = gateway
    token = client.get("/v1/models").json()["data"][0]["identity"]
    for headers in ({"X-Vortex-Model-Identity": token}, {}):
        reply = client.post(
            "/v1/chat/completions", headers=headers, json={"model": "chosen", "messages": []}
        )
        assert reply.status_code == 200
        assert json.loads(sent[-1].content)["model"] == "local/q"
        assert "X-Vortex-Model-Identity" not in sent[-1].headers
    assert len(sent) == 2


def test_unavailable_selection_stays_unavailable(gateway):
    """AC-65."""
    client, sent, _ = gateway
    token = client.get("/v1/models").json()["data"][0]["identity"]
    reply = client.post(
        "/v1/chat/completions",
        headers={"X-Vortex-Model-Identity": token},
        json={"model": "gone", "messages": []},
    )
    assert reply.status_code == 404
    assert not sent
