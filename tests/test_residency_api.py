"""A dropped model in GET /api/catalog, with the daemon running (AC-92..AC-94)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import psutil
import pytest

from tests import test_context_api as helpers

STATUS = "/v1/models/status"


@pytest.fixture()
def started() -> Iterator[list]:
    """Whatever a test's launch commands started is ended afterwards."""
    runtimes: list = []
    yield runtimes
    commands = [r.entry.launch_command for r in runtimes]
    for proc in psutil.process_iter(["cmdline"]):
        if proc.info["cmdline"] in commands:
            proc.kill()


def _runtime(folder: Path, started: list, name: str, status: dict):
    row = {"id": helpers.ALIAS, "max_model_len": 4096}
    runtime = helpers.Runtime(folder, {**helpers._models(row), STATUS: status}, name)
    started.append(runtime)
    return runtime


def test_a_dropped_model_is_marked_and_still_answers(tmp_path: Path, started: list) -> None:
    dropped = {"models": [{"id": helpers.ALIAS, "loaded": False, "is_loading": False}]}
    kept = {"models": [{"id": helpers.ALIAS, "loaded": True, "is_loading": False}]}
    one = _runtime(tmp_path, started, "one", {"body": dropped})
    two = _runtime(tmp_path, started, "two", {"body": kept})
    three = _runtime(tmp_path, started, "three", {"body": dropped, "delay": 60})
    with helpers._client(tmp_path, one.entry, two.entry, three.entry) as client:
        assert helpers._row(client, "one")["in_memory"] is None, "not running"
        for name in ("one", "two", "three"):
            helpers._act(client, "load", "ready", name)
        helpers._until(lambda: helpers._row(client, "one")["in_memory"] is False, "never marked")
        helpers._until(lambda: helpers._row(client, "two")["in_memory"] is True, "never confirmed")
        assert helpers._row(client, "three")["in_memory"] is None, "a hanging page says nothing"
        assert helpers._row(client, "one")["state"] == "ready", "clients still see it as served"
        assert "one" in [m["id"] for m in client.get("/v1/models").json()["data"]]
        chat = client.post("/v1/chat/completions", json={"model": "one", "messages": []})
        assert chat.status_code == 200, "the message goes through, so its server can reload it"
        helpers._act(client, "unload", "unloaded", "one")
        assert helpers._row(client, "one")["in_memory"] is None
