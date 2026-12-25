"""When each model was added and last used (AC-99, AC-100)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import pytest

from vortex import model_history

EMPTY = {"added_on": None, "added_approx": False, "last_used": None}


def _noon(year: int, month: int, day: int) -> float:
    return time.mktime((year, month, day, 12, 0, 0, 0, 0, -1))


class Clock:
    def __init__(self, now: float) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def test_a_new_model_gets_todays_date_once(tmp_path: Path) -> None:
    clock = Clock(_noon(2026, 12, 25))
    history = model_history.ModelHistory(tmp_path / "h.json", clock)
    assert history.view("a") == EMPTY
    history.note(["a"])
    clock.now = _noon(2027, 1, 3)
    history.note(["a", "b"])
    assert history.view("a") == {**EMPTY, "added_on": "2026-12-25"}
    assert history.view("b")["added_on"] == "2027-01-03"


def test_it_is_all_there_after_a_restart(tmp_path: Path) -> None:
    path = tmp_path / "deeper" / "h.json"
    clock = Clock(_noon(2026, 12, 25))
    first = model_history.ModelHistory(path, clock)
    first.note(iter(["a"]))
    first.used("a")
    assert model_history.ModelHistory(path).view("a") == {"added_on": "2026-12-25", "added_approx": False, "last_used": clock.now}
    assert [p.name for p in path.parent.iterdir()] == ["h.json"], "nothing half-written is left"


def test_a_recorded_approximate_date_is_kept(tmp_path: Path) -> None:
    path = tmp_path / "h.json"
    path.write_text(json.dumps({"a": {"added_on": "2026-09-16", "added_approx": True}}))
    history = model_history.ModelHistory(path)
    history.note(["a"])
    history.used("a")
    assert history.view("a")["added_on"] == "2026-09-16"
    assert history.view("a")["added_approx"] is True


def test_a_busy_model_is_written_at_most_once_a_minute(tmp_path: Path) -> None:
    path = tmp_path / "h.json"
    clock = Clock(1000.0)
    history = model_history.ModelHistory(path, clock)
    history.used("a")
    path.unlink()
    clock.now = 1059.0
    history.used("a")
    assert not path.exists()
    clock.now = 1061.0
    history.used("a")
    assert json.loads(path.read_text())["a"]["last_used"] == 1061.0
    clock.now = 500.0
    history.used("a")
    assert history.view("a")["last_used"] == 500.0, "a corrected clock is followed"


@pytest.mark.parametrize("text", ["{not json", "[1]", '{"a": 3}'])
def test_an_unreadable_file_is_left_alone(tmp_path: Path, text: str) -> None:
    path = tmp_path / "h.json"
    path.write_text(text)
    history = model_history.ModelHistory(path)
    history.note(["a"])
    history.used("a")
    assert history.view("a")["last_used"] is not None, "this run still knows"
    assert path.read_text() == text


def test_a_failed_write_never_stops_a_model(tmp_path: Path) -> None:
    (tmp_path / "file").write_text("")
    history = model_history.ModelHistory(tmp_path / "file" / "h.json")
    history.used("a")
    assert history.view("a")["last_used"] is not None


def test_without_a_file_it_only_remembers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    history = model_history.ModelHistory()
    history.note(["a"])
    assert history.view("a")["added_on"] is not None
    assert list(tmp_path.iterdir()) == []
