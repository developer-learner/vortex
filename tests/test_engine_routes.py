"""The engine-updates routes, and nothing starting on an engine being replaced (v80)."""

import socket
import threading
import time

import pytest
from fastapi.testclient import TestClient

from vortex.app import build_app
from vortex.catalog import Catalog, CatalogEntry
from vortex.engine_routes import engine_users
from vortex.engine_updates import EngineUpdates
from vortex.engine_versions import ENGINES, EngineVersion

ENGINE = {e.name: e for e in ENGINES}


def entry(public_id: str, runtime: str, **more: object) -> CatalogEntry:
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    base = f"http://127.0.0.1:{port}/v1"
    return CatalogEntry.model_validate({
        "public_id": public_id, "runtime": runtime, "engine": runtime, "port": port,
        "launch_command": ["/usr/bin/false"], "ready_url": f"{base}/models",
        "chat_endpoint": f"{base}/chat/completions", "exclusive": False, **more})


class Page:
    def __init__(self) -> None:
        self.gate = threading.Event()
        self.gate.set()
        self.installed: list[str] = []
        self.stopped: list[str] = []
        self.updates = EngineUpdates(lambda _e: [], self.versions, self.install, 0.01)
        self.client = TestClient(build_app(
            catalog=Catalog(entries=[entry("muse", "omlx"), entry("qwen", "splash")]),
            engine_updates=self.updates,
            on_shutdown=lambda: self.stopped.append("stop"), on_restart=lambda: self.stopped.append("restart")))

    def versions(self, refresh: bool = True) -> list[EngineVersion]:
        done = "omlx" in self.installed
        return [EngineVersion("omlx", "0.9.1" if done else "0.8.7", "0.9.1", not done),
                EngineVersion("splash", "2.0.4", "2.0.4", False)]

    def install(self, version: EngineVersion) -> None:
        self.gate.wait(5)
        self.installed.append(version.name)

    def rest(self) -> dict:
        return self.until(lambda v: v["activity"] == "")

    def until(self, check) -> dict:
        end = time.monotonic() + 5
        while time.monotonic() < end:
            view = self.client.get("/api/engine-updates").json()
            if check(view):
                return view
            threading.Event().wait(0.005)
        raise AssertionError(view)


@pytest.fixture
def desk(tmp_path, monkeypatch) -> Page:
    monkeypatch.chdir(tmp_path)
    return Page()


def test_scan_then_update_the_ticked_engine(desk) -> None:
    assert desk.client.get("/api/engine-updates").json()["engines"] == []
    assert desk.client.post("/api/engine-updates/scan").status_code == 202
    assert [e["newer"] for e in desk.rest()["engines"]] == [True, False]
    reply = desk.client.post("/api/engine-updates/run", json={"engines": ["omlx"]})
    assert reply.status_code == 202 and set(reply.json()) == {"activity", "scanned", "error", "engines"}
    row = desk.rest()["engines"][0]
    assert (row["current"], row["status"]) == ("0.9.1", "updated") and desk.installed == ["omlx"]


@pytest.mark.parametrize("body", [{}, {"engines": "omlx"}, {"engines": [1]}, {"engines": []}, {"engines": ["splash"]}])
def test_a_wrong_choice_is_refused_with_a_reason(desk, body) -> None:
    desk.client.post("/api/engine-updates/scan")
    desk.rest()
    reply = desk.client.post("/api/engine-updates/run", json=body)
    assert reply.status_code == 400 and reply.json()["detail"]["message"]
    assert desk.installed == []


def test_nothing_starts_on_an_engine_while_it_is_replaced(desk) -> None:
    desk.client.post("/api/engine-updates/scan")
    desk.rest()
    desk.gate.clear()
    desk.client.post("/api/engine-updates/run", json={"engines": ["omlx"]})
    desk.until(lambda v: v["engines"][0]["status"] == "updating")
    for path in ("/api/models/muse/load", "/api/restart", "/api/shutdown"):
        reply = desk.client.post(path)
        assert reply.status_code == 409, path
        assert reply.json()["detail"] == {"message": "oMLX is being updated", "busy": True}
    assert desk.client.post("/api/models/qwen/load").status_code == 202
    for path in ("/api/engine-updates/scan", "/api/engine-updates/run"):
        reply = desk.client.post(path, json={"engines": ["omlx"]})
        assert reply.status_code == 409 and reply.json()["detail"]["busy"] is True
    desk.gate.set()
    desk.rest()
    assert desk.stopped == [] and desk.installed == ["omlx"]
    assert desk.client.post("/api/models/muse/load").json().get("detail") != {
        "message": "oMLX is being updated", "busy": True}


def test_waiting_can_be_given_up_from_the_page(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    desk = Page()
    desk.updates = EngineUpdates(lambda _e: ["Muse"], desk.versions, desk.install, 0.01)
    desk.client = TestClient(build_app(catalog=Catalog(), engine_updates=desk.updates))
    desk.client.post("/api/engine-updates/scan")
    desk.rest()
    desk.client.post("/api/engine-updates/run", json={"engines": ["omlx"]})
    desk.until(lambda v: v["engines"][0]["status"] == "waiting")
    assert desk.client.post("/api/engine-updates/cancel").status_code == 200
    assert desk.rest()["engines"][0]["status"] == "" and desk.installed == []


class Ops:
    def __init__(self, busy: CatalogEntry | None = None) -> None:
        self.busy = busy

    def active(self) -> CatalogEntry | None:
        return self.busy


class Models:
    """The parts of the manager that say what is loaded."""

    def __init__(self, entries, loaded=(), starting=None) -> None:
        self.catalog, self.ops = Catalog(entries=entries), Ops(starting)
        self._loaded = list(loaded)

    def occupied_entries(self) -> list[CatalogEntry]:
        return self._loaded


def test_loaded_and_starting_models_use_their_engine() -> None:
    muse = entry("muse", "omlx", display_name="Muse Glimmer")
    nemo, qwen, gguf = entry("nemo", "omlx"), entry("qwen", "splash"), entry("gguf", "llama-server")
    users = engine_users(Models([muse, nemo, qwen, gguf], [muse, gguf], starting=nemo), others=lambda _f: False)
    assert users(ENGINE["omlx"]) == ["Muse Glimmer", "nemo"]
    assert users(ENGINE["llama.cpp"]) == ["gguf"]
    assert users(ENGINE["splash"]) == []


def test_a_program_outside_vortex_also_uses_an_engine() -> None:
    asked: list[str] = []
    users = engine_users(Models([]), others=lambda folder: asked.append(folder) or "mtplx" in folder)
    assert users(ENGINE["mtplx"]) == ["another program"] and users(ENGINE["splash"]) == []
    assert asked == ["/opt/homebrew/Cellar/mtplx/", "/opt/homebrew/Cellar/splash/"]


def test_a_running_program_is_found_by_its_folder(monkeypatch) -> None:
    class Process:
        def __init__(self, exe, cmdline) -> None:
            self.info = {"exe": exe, "cmdline": cmdline}

    running = [Process(None, None), Process("/usr/bin/python3", ["python3", "/opt/homebrew/Cellar/mtplx/3/x.py"]),
               Process("/Applications/oMLX.app/Contents/MacOS/omlx-cli", [])]
    monkeypatch.setattr("vortex.engine_routes.psutil.process_iter", lambda _attrs: running)
    users = engine_users(Models([]))
    assert users(ENGINE["mtplx"]) and users(ENGINE["omlx"]) and not users(ENGINE["splash"])
