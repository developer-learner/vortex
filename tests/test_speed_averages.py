"""Average speeds for today, 7 days and all time, kept across restarts (AC-128)."""

from __future__ import annotations

import json
from pathlib import Path

from vortex.speed_averages import SAVE_EVERY, SpeedAverages

DAY = 86400.0
NOON = 1_798_000_000.0 - 1_798_000_000.0 % DAY + 43200


class Clock:
    def __init__(self) -> None:
        self.at = NOON

    def __call__(self) -> float:
        return self.at


def test_an_average_is_all_tokens_over_all_writing_time() -> None:
    averages = SpeedAverages(clock=Clock())
    averages.add("m", "alone", [1000, 10, 1, 0])
    averages.add("m", "alone", [10, 1, 1, 0])
    expected = {"tps": 91.8, "answers": 2, "about": False}
    view = averages.view("m")
    assert view["today"] == view["week"] == view["all_time"] == expected
    assert view["sharing"] is None and view["first_word_s"] is None
    assert set(averages.view("other").values()) == {None}


def test_days_leave_the_week_and_stay_in_all_time() -> None:
    clock = Clock()
    averages = SpeedAverages(clock=clock)
    averages.add("m", "alone", [100, 1, 1, 0])
    clock.at += 6 * DAY
    assert averages.view("m")["today"] is None
    assert averages.view("m")["week"]["tps"] == 100
    clock.at += DAY
    averages.add("m", "alone", [300, 1, 1, 0])
    view = averages.view("m")
    assert (view["today"]["tps"], view["week"]["tps"], view["all_time"]["tps"]) == (300, 300, 200)


def test_sharing_waiting_and_estimates_are_kept_apart() -> None:
    averages = SpeedAverages(clock=Clock())
    averages.add("m", "sharing", [50, 1, 1, 0])
    averages.add("m", "wait", [0, 0.2, 1, 0])
    averages.add("m", "wait", [0, 0.4, 1, 0])
    view = averages.view("m")
    assert view["all_time"] is None and view["today"] is None
    assert view["sharing"] == {"tps": 50, "answers": 1, "about": False}
    assert view["first_word_s"] == 0.3
    averages.add("m", "alone", [50, 1, 1, 1])
    averages.add("m", "alone", [50, 1, 1, 0])
    assert averages.view("m")["all_time"]["about"] is True


def test_the_averages_and_the_switch_survive_a_restart(tmp_path: Path) -> None:
    path, clock = tmp_path / "data" / "live.json", Clock()
    averages = SpeedAverages(path, clock)
    assert averages.on is True, "measuring starts on"
    averages.add("m", "alone", [100, 1, 1, 0])
    averages.add("m", "alone", [100, 1, 1, 0])
    assert SpeedAverages(path, clock).view("m")["today"]["answers"] == 1, "not saved for every answer"
    clock.at += SAVE_EVERY
    averages.add("m", "alone", [100, 1, 1, 0])
    assert SpeedAverages(path, clock).view("m") == averages.view("m")
    averages.on = False
    averages.save()
    assert SpeedAverages(path, clock).on is False
    assert set(json.loads(path.read_text())) == {"on", "models"}
