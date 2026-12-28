"""Answers through /v1/chat/completions are measured and left unchanged (AC-127, AC-129)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from tests import test_context_api as helpers
from vortex.app import build_app
from vortex.catalog import Catalog

TIMINGS = {"predicted_n": 50, "predicted_ms": 500.0}
WHOLE = {"choices": [{"message": {"role": "assistant", "content": "hi"}, "finish_reason": "stop"}],
         "usage": {"completion_tokens": 50}, "timings": TIMINGS}
STREAM = (b': keepalive\n\ndata: {"choices":[{"delta":{"content":"hi"},"finish_reason":null}]}\n\n'
          b'data: {"choices":[{"delta":{},"finish_reason":"stop"}],"timings":'
          + json.dumps(TIMINGS).encode() + b"}\n\ndata: [DONE]\n\n")


@pytest.fixture(scope="module")
def runtime(tmp_path_factory: pytest.TempPathFactory) -> Iterator[helpers.Runtime]:
    one = helpers.Runtime(tmp_path_factory.mktemp("live"), helpers._models({"id": helpers.ALIAS}))
    yield one
    helpers._end([one])


@pytest.fixture(scope="module")
def client(tmp_path_factory: pytest.TempPathFactory, runtime: helpers.Runtime) -> Iterator[TestClient]:
    folder = tmp_path_factory.mktemp("side")
    app = build_app(catalog=Catalog(entries=[runtime.entry]), sidecar_dir=folder,
                    live_speed_path=folder / "live.json")
    with TestClient(app) as one:
        assert one.get("/api/live-speed").json() == {"on": True, "models": []}
        helpers._act(one, "load", "ready")
        yield one


def _answers(client: TestClient) -> int:
    rows = client.get("/api/live-speed").json()["models"]
    return rows[0]["all_time"]["answers"] if rows and rows[0]["all_time"] else 0


@pytest.mark.parametrize("model", ["m1", "auto"])
@pytest.mark.parametrize("stream", [False, True])
def test_a_finished_answer_counts_and_arrives_unchanged(
    client: TestClient, runtime: helpers.Runtime, model: str, stream: bool
) -> None:
    before = _answers(client)
    with respx.mock:
        route = respx.post(runtime.entry.chat_endpoint)
        route.respond(200, content=STREAM) if stream else route.respond(200, json=WHOLE)
        reply = client.post("/v1/chat/completions", json={"model": model, "messages": [], "stream": stream})
        sent = json.loads(route.calls.last.request.content)
    asked = {"model": helpers.ALIAS, "messages": [], "stream": stream}
    thinking = {"chat_template_kwargs": {"enable_thinking": True}}
    assert sent == {**asked, **thinking}, "only the thinking switch adds to the question"
    if stream:
        assert reply.content == STREAM
    else:
        assert reply.json() == {**WHOLE, **({"model": "m1"} if model == "auto" else {})}
    assert _answers(client) == before + 1
    row = client.get("/api/live-speed").json()["models"][0]
    assert row["all_time"]["tps"] == 100.0 and (row["jobs"], row["now"]) == (0, None)


@pytest.mark.parametrize("model", ["m1", "auto"])
@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize("fault", [503, httpx.ConnectError("down"), httpx.ReadTimeout("slow")])
def test_a_failed_answer_leaves_nothing_under_way(
    client: TestClient, runtime: helpers.Runtime, model: str, stream: bool, fault: object
) -> None:
    before = _answers(client)
    with respx.mock:
        route = respx.post(runtime.entry.chat_endpoint)
        route.respond(fault, json={}) if isinstance(fault, int) else route.mock(side_effect=fault)
        reply = client.post("/v1/chat/completions", json={"model": model, "messages": [], "stream": stream})
    assert reply.status_code >= 500
    helpers._until(lambda: bool(client.get("/api/live-speed").json()["models"]), "the model is not listed")
    row = client.get("/api/live-speed").json()["models"][0]
    assert row["jobs"] == 0 and _answers(client) == before


def test_the_switch_stops_measuring_and_keeps_the_averages(
    client: TestClient, runtime: helpers.Runtime, tmp_path: Path
) -> None:
    before = _answers(client)
    assert client.post("/api/live-speed", json={"on": "maybe"}).status_code == 422
    assert client.post("/api/live-speed", json={"on": False}).json() == {"on": False}
    assert client.get("/api/live-speed").json() == {"on": False, "models": []}
    with respx.mock:
        respx.post(runtime.entry.chat_endpoint).respond(200, content=STREAM)
        reply = client.post("/v1/chat/completions", json={"model": "m1", "messages": [], "stream": True})
    assert reply.content == STREAM
    assert client.post("/api/live-speed", json={"on": True}).json() == {"on": True}
    assert _answers(client) == before


def test_closing_vortex_saves_the_averages(tmp_path: Path) -> None:
    path = tmp_path / "live.json"
    app = build_app(catalog=Catalog(entries=[]), sidecar_dir=tmp_path / "side", live_speed_path=path)
    with TestClient(app):
        assert not path.exists()
    assert json.loads(path.read_text()) == {"on": True, "models": {}}
