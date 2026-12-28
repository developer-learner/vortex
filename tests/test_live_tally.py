"""What a finished answer adds to the averages (AC-128)."""

from __future__ import annotations

from vortex.live_meter import Meter
from vortex.live_tally import CHARS_PER_TOKEN, Tally
from vortex.speed_averages import SpeedAverages


def finished(chars: int, seconds: float, tokens: float = 0) -> Meter:
    meter = Meter("m", lambda: 10.0, lambda: True, lambda _: None)
    meter.first, meter.last, meter.chars, meter.tokens = 10.5, 10.5 + seconds, chars, tokens
    return meter


def test_the_models_own_count_replaces_the_estimate() -> None:
    averages = SpeedAverages()
    tally = Tally(averages)
    assert tally.size("m") == CHARS_PER_TOKEN
    tally.add(finished(chars=300, seconds=1, tokens=100))
    assert tally.size("m") == 3 and tally.size("other") == CHARS_PER_TOKEN
    assert averages.view("m")["today"] == {"tps": 100, "answers": 1, "about": False}
    tally.add(finished(chars=300, seconds=1))
    assert averages.view("m")["today"] == {"tps": 100, "answers": 2, "about": True}


def test_an_impossible_speed_is_left_out() -> None:
    averages = SpeedAverages()
    Tally(averages).add(finished(chars=8000, seconds=0.01))
    Tally(averages).add(finished(chars=8000, seconds=0))
    assert averages.view("m")["all_time"] is None and averages.view("m")["first_word_s"] == 0.5
