"""Measuring answers on their way through, with the switch (AC-127, AC-129)."""

from __future__ import annotations

import json

import pytest
from vortex.live_meter import Meter
from vortex.live_speed import STALE_SECONDS, LiveSpeed
from vortex.speed_averages import SpeedAverages


class Clock:
    at = 100.0

    def __call__(self) -> float:
        return self.at


@pytest.fixture()
def clock() -> Clock:
    return Clock()


@pytest.fixture()
def live(clock: Clock) -> LiveSpeed:
    return LiveSpeed(SpeedAverages(), clock)


def piece(text: str = "", end: bool = False, **more: object) -> bytes:
    choice = {"delta": {"content": text}, "finish_reason": "stop" if end else None}
    return b"data: " + json.dumps({"choices": [choice], **more}).encode() + b"\n\n"


def write(meter: Meter, clock: Clock, pieces: int, every: float = 0.1) -> None:
    for _ in range(pieces):
        clock.at += every
        meter.feed(piece("x" * 40))


def test_a_streamed_answer_shows_live_and_then_counts(live: LiveSpeed, clock: Clock) -> None:
    meter = live.begin("m")
    clock.at += 0.4
    assert live.now("m") == (1, None), "no speed before the first word"
    write(meter, clock, 11)
    assert live.now("m") == (1, 100.0)
    assert live.now("other") == (0, None)
    meter.feed(piece(end=True, usage={"completion_tokens": 220}))
    meter.end()
    meter.end()
    assert live.now("m") == (0, None)
    view = live.averages.view("m")
    assert view["today"] == {"tps": 220.0, "answers": 1, "about": False}
    assert view["first_word_s"] == 0.5
    meter = live.begin("m")
    write(meter, clock, 11)
    assert live.now("m") == (1, 200.0), "the model's own token size is used from then on"


def test_the_live_speed_follows_the_last_moments_only(live: LiveSpeed, clock: Clock) -> None:
    meter = live.begin("m")
    write(meter, clock, 100)
    write(meter, clock, 40, every=0.2)
    assert live.now("m")[1] == pytest.approx(50, rel=0.05)
    clock.at += 60
    assert live.now("m")[1] < 1


def test_the_engines_own_time_wins_and_whole_answers_need_it(live: LiveSpeed) -> None:
    timings = {"predicted_n": 50, "predicted_ms": 500.0}
    answer = {"choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}],
              "usage": {"completion_tokens": 50}}
    live.begin("m").whole(json.dumps(answer).encode())
    assert live.averages.view("m")["today"] is None
    live.begin("m").whole(json.dumps({**answer, "timings": timings}).encode())
    view = live.averages.view("m")
    assert view["today"] == {"tps": 100.0, "answers": 1, "about": False}
    assert view["first_word_s"] is None


def test_an_answer_that_breaks_off_does_not_count(live: LiveSpeed, clock: Clock) -> None:
    meter = live.begin("m")
    write(meter, clock, 20)
    meter.end()
    live.begin("m").whole(b'{"detail": "Loading model"}')
    assert set(live.averages.view("m").values()) == {None}
    assert live.now("m") == (0, None)


def test_an_answer_handed_over_in_one_go_has_no_speed(live: LiveSpeed, clock: Clock) -> None:
    meter = live.begin("m")
    clock.at += 5
    meter.feed(piece("x" * 4000))
    clock.at += 0.01
    meter.feed(piece("x" * 4000, end=True))
    meter.end()
    assert live.averages.view("m")["today"] is None


def test_without_a_count_the_average_says_it_is_estimated(live: LiveSpeed, clock: Clock) -> None:
    meter = live.begin("m")
    write(meter, clock, 11)
    meter.feed(piece(end=True))
    meter.end()
    assert live.averages.view("m")["today"] == {"tps": 110.0, "answers": 1, "about": True}


def test_answers_at_the_same_time_count_as_sharing(live: LiveSpeed, clock: Clock) -> None:
    first, second, elsewhere = live.begin("m"), live.begin("m"), live.begin("n")
    for _ in range(11):
        clock.at += 0.1
        for meter in (first, second, elsewhere):
            meter.feed(piece("x" * 40))
    assert live.now("m") == (2, 100.0), "the speed of each, not of both together"
    for meter in (first, second, elsewhere):
        meter.feed(piece(end=True, usage={"completion_tokens": 100}))
        meter.end()
    assert live.averages.view("m")["sharing"]["answers"] == 2
    assert live.averages.view("m")["all_time"] is None
    assert live.averages.view("n")["all_time"]["answers"] == 1


@pytest.mark.parametrize("start", [True, False])
def test_the_switch_works_in_the_middle_of_an_answer(live: LiveSpeed, clock: Clock, start: bool) -> None:
    live.switch(start)
    meter = live.begin("m")
    write(meter, clock, 11)
    assert (live.now("m")[1] is not None) is start
    live.switch(not start)
    write(meter, clock, 11)
    if not start:
        assert live.now("m") == (1, 100.0), "the gauge starts within the answer"
    live.switch(True)
    meter.feed(piece(end=True, usage={"completion_tokens": 50}))
    meter.end()
    assert set(live.averages.view("m").values()) == {None}, "a partly measured answer is left out"


def test_switching_to_the_same_side_changes_nothing(live: LiveSpeed, clock: Clock) -> None:
    meter = live.begin("m")
    write(meter, clock, 5)
    live.switch(True)
    meter.feed(piece(end=True, usage={"completion_tokens": 50}))
    meter.end()
    assert live.averages.view("m")["today"]["answers"] == 1


def test_an_answer_nobody_ended_is_forgotten(live: LiveSpeed, clock: Clock) -> None:
    live.begin("m")
    clock.at += STALE_SECONDS + 1
    assert live.now("m") == (0, None)
