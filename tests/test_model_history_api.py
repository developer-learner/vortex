"""GET /api/catalog says when a model was added and last used (AC-99, AC-100)."""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from pathlib import Path

import pytest
import respx
from fastapi.testclient import TestClient

from tests import test_context_api as helpers
from vortex import model_history
from vortex.app import build_app
from vortex.catalog import Catalog, CatalogEntry


@pytest.fixture()
def runtime(tmp_path: Path) -> Iterator[helpers.Runtime]:
    one = helpers.Runtime(tmp_path, helpers._models({"id": helpers.ALIAS}))
    yield one
    helpers._end([one])


def _client(folder: Path, entry: CatalogEntry, history: str) -> TestClient:
    return TestClient(build_app(catalog=Catalog(entries=[entry]), sidecar_dir=folder / "side",
                                history_path=folder / history))


def test_loading_counts_as_use_and_survives_a_restart(tmp_path: Path, runtime: helpers.Runtime) -> None:
    with _client(tmp_path, runtime.entry, "h.json") as client:
        row = helpers._row(client)
        assert row["added_on"] == time.strftime("%Y-%m-%d") and row["added_approx"] is False
        assert row["last_used"] is None
        helpers._act(client, "load", "ready")
        helpers._until(lambda: helpers._row(client)["last_used"] is not None, "loading was not recorded")
        used = helpers._row(client)["last_used"]
        assert abs(time.time() - used) < 60
        helpers._act(client, "unload", "unloaded")
    with _client(tmp_path, runtime.entry, "h.json") as client:
        assert helpers._row(client)["last_used"] == used


@pytest.mark.parametrize("stream", [False, True])
@pytest.mark.parametrize("status", [200, 503])
def test_only_an_answered_message_counts_as_use(
    tmp_path: Path, runtime: helpers.Runtime, monkeypatch: pytest.MonkeyPatch, stream: bool, status: int
) -> None:
    monkeypatch.setattr(model_history, "SAVE_EVERY_SECONDS", 0)
    client = _client(tmp_path, runtime.entry, "h.json")
    helpers._act(client, "load", "ready")
    helpers._until(lambda: helpers._row(client)["last_used"] is not None, "loading was not recorded")
    before = helpers._row(client)["last_used"]
    message = {"model": "m1", "messages": [], "stream": stream}
    with respx.mock:
        respx.post(runtime.entry.chat_endpoint).respond(status, json={})
        assert client.post("/v1/chat/completions", json=message).status_code == status
    assert (helpers._row(client)["last_used"] > before) == (status == 200)


def test_a_running_vortex_dates_a_model_it_is_given(tmp_path: Path, runtime: helpers.Runtime) -> None:
    path = tmp_path / "h.json"
    path.write_text(json.dumps({"m1": {"added_on": "2026-09-16", "added_approx": True}}))
    with _client(tmp_path, runtime.entry, "h.json") as client:
        row = helpers._row(client)
        assert (row["added_on"], row["added_approx"], row["last_used"]) == ("2026-09-16", True, None)
    assert "last_used" not in json.loads(path.read_text())["m1"], "nothing new, nothing written"
