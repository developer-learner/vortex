"""One scan or update at a time; an engine in use waits (v80)."""

import threading
import time
from dataclasses import replace

import pytest
from vortex.engine_updates import EngineBusy, EngineUpdates
from vortex.engine_versions import EngineError, EngineVersion


class Bench:
    """Engines on a test bench: who uses them, what is installed, what goes wrong."""

    def __init__(self) -> None:
        self.found = {
            "omlx": EngineVersion("omlx", "0.8.7", "0.9.1", True),
            "splash": EngineVersion("splash", "1.7.6", "2.0.4", True),
            "mtplx": EngineVersion("mtplx", "3.3.0", "3.3.0", False),
        }
        self.users: dict[str, list[str]] = {}
        self.broken: dict[str, str] = {}
        self.installed: list[str] = []
        self.refreshed: list[bool] = []
        self.gate = threading.Event()
        self.gate.set()
        self.scan_error = ""
        self.sticks = False
        self.updates = EngineUpdates(lambda e: self.users.get(e.name, []), self.versions, self.install, 0.01)

    def versions(self, refresh: bool = True) -> list[EngineVersion]:
        self.refreshed.append(refresh)
        if refresh:
            self.gate.wait(5)
        if self.scan_error:
            raise EngineError(self.scan_error)
        return list(self.found.values())

    def install(self, version: EngineVersion) -> None:
        self.gate.wait(5)
        if version.name in self.broken:
            raise EngineError(self.broken[version.name])
        self.installed.append(version.name)
        if not self.sticks:
            self.found[version.name] = replace(version, current=version.latest, newer=False)

    def until(self, check) -> dict:
        end = time.monotonic() + 5
        while time.monotonic() < end:
            view = self.updates.view()
            if check(view):
                return view
            threading.Event().wait(0.005)
        raise AssertionError(view)

    def rest(self) -> dict:
        return self.until(lambda v: v["activity"] == "")

    def status(self, name: str) -> tuple[str, str]:
        row = next(r for r in self.updates.view()["engines"] if r["name"] == name)
        return row["status"], row["message"]


@pytest.fixture
def bench() -> Bench:
    bench = Bench()
    bench.updates.scan()
    bench.rest()
    return bench


def test_nothing_is_shown_before_the_first_scan() -> None:
    assert Bench().updates.view() == {"activity": "", "scanned": False, "error": "", "engines": []}


def test_a_scan_lists_current_and_latest(bench) -> None:
    view = bench.updates.view()
    assert view["scanned"] is True and bench.refreshed == [True]
    assert view["engines"][1] == {"name": "splash", "title": "Splash", "current": "1.7.6",
                                  "latest": "2.0.4", "newer": True, "status": "", "message": ""}
    assert [r["name"] for r in view["engines"]] == ["omlx", "splash", "mtplx"]


def test_a_failed_scan_says_why_and_keeps_the_last_list(bench) -> None:
    bench.scan_error = "no internet"
    bench.updates.scan()
    view = bench.rest()
    assert view["error"] == "no internet" and len(view["engines"]) == 3
    bench.scan_error = ""
    bench.updates.scan()
    assert bench.rest()["error"] == ""


def test_only_the_chosen_engine_is_updated(bench) -> None:
    bench.updates.start(["splash"])
    view = bench.rest()
    assert bench.installed == ["splash"] and bench.refreshed == [True, False]
    assert bench.status("splash") == ("updated", "") and bench.status("omlx") == ("", "")
    row = view["engines"][1]
    assert (row["current"], row["newer"]) == ("2.0.4", False)


def test_an_engine_in_use_waits_while_the_others_go_on(bench) -> None:
    bench.users["omlx"] = ["Muse", "Nemo"]
    bench.updates.start(["omlx", "splash"])
    bench.until(lambda _v: bench.status("splash")[0] == "updated" and bench.status("omlx")[0] == "waiting")
    assert bench.status("omlx") == ("waiting", "in use by Muse, Nemo")
    assert bench.installed == ["splash"] and bench.updates.view()["activity"] == "update"
    bench.users.clear()
    bench.rest()
    assert bench.installed == ["splash", "omlx"] and bench.status("omlx")[0] == "updated"


def test_waiting_can_be_given_up(bench) -> None:
    bench.users["omlx"] = ["Muse"]
    bench.updates.start(["omlx"])
    bench.until(lambda _v: bench.status("omlx")[0] == "waiting")
    bench.updates.cancel()
    bench.rest()
    assert bench.installed == [] and bench.status("omlx") == ("", "")
    bench.users.clear()
    bench.updates.start(["omlx"])
    bench.rest()
    assert bench.installed == ["omlx"]


def test_giving_up_does_not_break_off_an_update(bench) -> None:
    bench.gate.clear()
    bench.updates.start(["omlx", "splash"])
    bench.until(lambda _v: bench.status("omlx")[0] == "updating")
    assert bench.status("splash") == ("queued", "")
    bench.updates.cancel()
    bench.gate.set()
    bench.rest()
    assert bench.installed == ["omlx"]
    assert bench.status("omlx")[0] == "updated" and bench.status("splash") == ("", "")


def test_a_failure_is_told_and_the_next_engine_goes_on(bench) -> None:
    bench.broken["omlx"] = "the disk is full"
    bench.updates.start(["omlx", "splash"])
    bench.rest()
    assert bench.status("omlx") == ("failed", "the disk is full")
    assert bench.installed == ["splash"] and bench.updates.installing() is None


def test_an_update_that_changed_nothing_is_a_failure(bench) -> None:
    bench.sticks = True
    bench.updates.start(["splash"])
    bench.rest()
    assert bench.status("splash") == ("failed", "still at 1.7.6")


def test_the_engine_being_replaced_is_held(bench) -> None:
    assert bench.updates.installing() is None
    bench.gate.clear()
    bench.updates.start(["splash"])
    bench.until(lambda _v: bench.status("splash")[0] == "updating")
    held = bench.updates.installing()
    assert held is not None and held.name == "splash"
    bench.gate.set()
    bench.rest()
    assert bench.updates.installing() is None


def test_the_engine_is_held_before_looking_who_uses_it() -> None:
    seen: list[object] = []
    bench = Bench()
    bench.updates = EngineUpdates(
        lambda _e: seen.append(bench.updates.installing()) or [], bench.versions, bench.install, 0.01)
    bench.updates.scan()
    bench.rest()
    bench.updates.start(["omlx"])
    bench.rest()
    assert [e.name for e in seen] == ["omlx"]


def test_one_thing_at_a_time(bench) -> None:
    bench.gate.clear()
    bench.updates.start(["omlx"])
    with pytest.raises(EngineBusy, match="an update is running"):
        bench.updates.scan()
    with pytest.raises(EngineBusy, match="an update is running"):
        bench.updates.start(["splash"])
    bench.gate.set()
    bench.rest()
    bench.gate.clear()
    bench.updates.scan()
    with pytest.raises(EngineBusy, match="a scan is running"):
        bench.updates.start(["splash"])
    bench.gate.set()
    bench.rest()


@pytest.mark.parametrize("names", [[], ["mtplx"], ["ollama"], ["omlx", "ollama"]])
def test_only_engines_with_a_newer_version_can_be_updated(bench, names) -> None:
    with pytest.raises(ValueError, match="no newer version"):
        bench.updates.start(names)
    assert bench.installed == [] and bench.updates.view()["activity"] == ""
