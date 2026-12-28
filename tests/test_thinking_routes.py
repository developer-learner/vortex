"""POST /api/models/{public_id}/thinking (AC-136)."""

from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from vortex.thinking import ThinkingStore
from vortex.thinking_routes import register_thinking_routes

from tests.test_answers_api import _Gateway
from vortex.catalog import Catalog


def _client(store: ThinkingStore) -> TestClient:
    app = FastAPI()
    register_thinking_routes(app, Catalog(entries=[_Gateway._entry("m1", 9)]), store)
    return TestClient(app)


def test_the_switch_goes_off_and_on() -> None:
    store = ThinkingStore(None)
    client = _client(store)
    for on in (False, False, True):
        reply = client.post("/api/models/m1/thinking", json={"on": on})
        assert (reply.status_code, reply.json()) == (200, {"public_id": "m1", "thinking": on})
        assert store.is_on("m1", "splash") is on


def test_an_unknown_model_is_refused() -> None:
    store = ThinkingStore(None)
    assert _client(store).post("/api/models/other/thinking", json={"on": False}).status_code == 404
    assert store.is_on("other", "splash")


@pytest.mark.parametrize("body", [{}, {"on": None}, {"on": "false"}, {"on": 0}, []])
def test_only_true_or_false_is_taken(body: object) -> None:
    store = ThinkingStore(None)
    assert _client(store).post("/api/models/m1/thinking", json=body).status_code == 422
    assert store.is_on("m1", "splash")
