"""GET /api/catalog carries each model's limit and where it came from (AC-80..AC-87).

Real child processes stand in for model servers, so stop, relaunch and
Vortex-restart behave as they do on the machine.
"""

from __future__ import annotations

import json
import socket
import subprocess
import sys
import time
from collections.abc import Callable, Iterator
from pathlib import Path

import httpx
import psutil
import pytest
from fastapi.testclient import TestClient

from vortex.app import build_app
from vortex.catalog import Catalog, CatalogEntry

SERVER = str(Path(__file__).parent / "limit_server.py")
ALIAS = "org/the-model"


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _models(*rows: dict, **page: object) -> dict:
    return {"/v1/models": {"body": {"object": "list", "data": list(rows)}, **page}}


class Runtime:
    """One catalog entry whose launch command starts a stand-in model server."""

    def __init__(self, folder: Path, pages: dict, public_id: str = "m1", **overrides: object) -> None:
        self.port = _free_port()
        self.pages_file = folder / f"{public_id}.json"
        self.set_pages(pages)
        self.entry = CatalogEntry.model_validate({
            "public_id": public_id, "runtime": "omlx", "engine": "omlx", "exclusive": False,
            "launch_command": [sys.executable, SERVER, str(self.port), str(self.pages_file)],
            "port": self.port, "ready_url": f"http://127.0.0.1:{self.port}/ready",
            "chat_endpoint": f"http://127.0.0.1:{self.port}/v1/chat/completions",
            "upstream_alias": ALIAS, **overrides})

    def set_pages(self, pages: dict) -> None:
        self.pages_file.write_text(json.dumps(pages))


def _end(runtimes: list[Runtime]) -> None:
    """End every server these runtimes started. The interpreter's own path is left
    out of the comparison: macOS reports a framework path, not sys.executable."""
    commands = [r.entry.launch_command[1:] for r in runtimes]
    for proc in psutil.process_iter(["cmdline"]):
        if (proc.info["cmdline"] or [])[1:] in commands:
            proc.kill()


@pytest.fixture()
def stop_after() -> Iterator[list[Runtime]]:
    """Whatever still listens on a test's ports afterwards is ended."""
    runtimes: list[Runtime] = []
    yield runtimes
    _end(runtimes)


def _client(folder: Path, *entries: CatalogEntry) -> TestClient:
    return TestClient(build_app(catalog=Catalog(entries=list(entries)), sidecar_dir=folder / "side"))


def _row(client: TestClient, public_id: str = "m1") -> dict:
    return next(e for e in client.get("/api/catalog").json()["entries"] if e["public_id"] == public_id)


def _until(check: Callable[[], bool], why: str) -> None:
    deadline = time.monotonic() + 40
    while time.monotonic() < deadline:
        if check():
            return
        time.sleep(0.05)
    raise AssertionError(why)


def _act(client: TestClient, action: str, done: str, public_id: str = "m1") -> None:
    op = client.post(f"/api/models/{public_id}/{action}").json()["operation"]
    _until(lambda: client.get(f"/api/operations/{op}").json()["state"] == done, f"{action} never finished")


def _limit(row: dict) -> tuple[int | None, str]:
    return row["ctx_size"], row["ctx_source"]


def _await_limit(client: TestClient, size: int, public_id: str = "m1") -> None:
    _until(lambda: _limit(_row(client, public_id)) == (size, "reported"), f"never reported {size}")


def test_a_new_model_on_a_known_engine_gets_its_limit(tmp_path: Path, stop_after: list) -> None:
    runtime = Runtime(tmp_path, _models({"id": ALIAS, "max_model_len": 777_216}))
    stop_after.append(runtime)
    client = _client(tmp_path, runtime.entry)
    assert _limit(_row(client)) == (None, "unknown")
    _act(client, "load", "ready")
    _await_limit(client, 777_216)
    assert runtime.entry.ctx_size is None, "the catalog entry itself is never changed"


def test_the_running_server_beats_the_catalog_until_it_stops(tmp_path: Path, stop_after: list) -> None:
    runtime = Runtime(tmp_path, _models({"id": ALIAS, "max_model_len": 65536}), ctx_size=131072)
    stop_after.append(runtime)
    client = _client(tmp_path, runtime.entry)
    assert _limit(_row(client)) == (131072, "catalog")
    _act(client, "load", "ready")
    _await_limit(client, 65536)
    _act(client, "unload", "unloaded")
    assert _limit(_row(client)) == (131072, "catalog")


def test_a_relaunch_with_a_different_limit_shows_the_new_one(tmp_path: Path, stop_after: list) -> None:
    runtime = Runtime(tmp_path, _models({"id": ALIAS, "max_model_len": 131072}))
    stop_after.append(runtime)
    client = _client(tmp_path, runtime.entry)
    _act(client, "load", "ready")
    _await_limit(client, 131072)
    _act(client, "unload", "unloaded")
    runtime.set_pages(_models({"id": ALIAS, "max_model_len": 32768}))
    _act(client, "load", "ready")
    assert _row(client)["ctx_size"] in (None, 32768), "the old limit is never shown again"
    _await_limit(client, 32768)


def test_a_model_already_running_when_vortex_starts(tmp_path: Path, stop_after: list) -> None:
    runtime = Runtime(tmp_path, _models({"id": ALIAS, "max_model_len": 1048576}))
    stop_after.append(runtime)
    first = _client(tmp_path, runtime.entry)
    _act(first, "load", "ready")
    _await_limit(_client(tmp_path, runtime.entry), 1048576)


def test_a_process_vortex_does_not_own_is_not_asked(tmp_path: Path, stop_after: list) -> None:
    runtime = Runtime(tmp_path, _models({"id": ALIAS, "max_model_len": 4096}))
    stop_after.append(runtime)
    subprocess.Popen(runtime.entry.launch_command)
    base = f"http://127.0.0.1:{runtime.port}"

    def answering() -> bool:
        try:
            return httpx.get(f"{base}/ready", timeout=1).status_code == 200
        except httpx.HTTPError:
            return False

    _until(answering, "stand-in server never started")
    client = _client(tmp_path, runtime.entry)
    time.sleep(1)
    assert _limit(_row(client)) == (None, "unknown")
    assert httpx.get(f"{base}/mock/hits", timeout=2).json() == {}


def test_two_models_each_get_their_own_limit_from_shared_lists(tmp_path: Path, stop_after: list) -> None:
    rows = [{"id": "first", "max_model_len": 1}, {"id": "a", "max_model_len": 1000},
            {"id": "b", "max_model_len": 2000}]
    one = Runtime(tmp_path, _models(*rows), "one", upstream_alias="a")
    two = Runtime(tmp_path, _models(*rows), "two", upstream_alias="b")
    stop_after.extend([one, two])
    client = _client(tmp_path, one.entry, two.entry)
    _act(client, "load", "ready", "one")
    _act(client, "load", "ready", "two")
    _await_limit(client, 1000, "one")
    _await_limit(client, 2000, "two")


def test_a_hanging_limit_page_blocks_nothing(tmp_path: Path, stop_after: list) -> None:
    pages = _models({"id": ALIAS, "max_model_len": 4096}, delay=60)
    runtime = Runtime(tmp_path, pages, ctx_size=8192)
    stop_after.append(runtime)
    client = _client(tmp_path, runtime.entry)
    _act(client, "load", "ready")
    began = time.monotonic()
    row = _row(client)
    assert client.get("/v1/models").json()["data"][0]["id"] == "m1"
    chat = client.post("/v1/chat/completions", json={"model": "m1", "messages": []})
    assert time.monotonic() - began < 2.5
    assert chat.status_code == 200
    assert row["state"] == "ready"
    assert _limit(row) == (8192, "catalog")


def test_a_nonsense_answer_falls_back(tmp_path: Path, stop_after: list) -> None:
    folder = tmp_path / "model"
    folder.mkdir()
    (folder / "config.json").write_text('{"max_position_embeddings": 262144}')
    pages = _models({"id": ALIAS, "max_model_len": "plenty"})
    runtime = Runtime(tmp_path, pages, source_path=str(folder))
    stop_after.append(runtime)
    client = _client(tmp_path, runtime.entry)
    _act(client, "load", "ready")
    time.sleep(1)
    assert _limit(_row(client)) == (262144, "estimated")


def test_reading_the_catalog_never_asks_the_model_server(tmp_path: Path, stop_after: list) -> None:
    runtime = Runtime(tmp_path, _models({"id": ALIAS, "max_model_len": 4096}))
    stop_after.append(runtime)
    client = _client(tmp_path, runtime.entry)
    _act(client, "load", "ready")
    _await_limit(client, 4096)
    hits_url = f"http://127.0.0.1:{runtime.port}/mock/hits"
    before = httpx.get(hits_url, timeout=2).json()
    assert before == {"/v1/models": 1}, "read once"
    for _ in range(5):
        client.get("/api/catalog")
        client.get("/v1/models")
    assert httpx.get(hits_url, timeout=2).json() == before
