"""The banner says what is loaded, and when Vortex is gone (AC-132, AC-133)."""

from __future__ import annotations

import pytest
from tests.banner_run import run, with_node
from vortex.banner_state import BANNER_STATE_JS

SCRIPT = f"(function () {{ {BANNER_STATE_JS} }})();"


def test_the_words_for_a_missing_vortex_are_there() -> None:
    assert "Vortex is not running" in BANNER_STATE_JS and "/api/status" in BANNER_STATE_JS


@with_node
@pytest.mark.parametrize(("loaded", "words", "look"), [
    (0, "no model loaded", "state"), (1, "1 model loaded", "state up"), (3, "3 models loaded", "state up")])
def test_the_banner_says_what_is_loaded(loaded: int, words: str, look: str) -> None:
    page = run(SCRIPT, "out.every = timers.map(function (t) { return t[1]; });", loaded=loaded)
    assert page["state"] == f"{words} · 71 of 128 GB used" and page["look"] == look
    assert page["every"] == [2000]


@with_node
def test_the_banner_says_when_vortex_is_gone() -> None:
    page = run(SCRIPT, "DOWN = true; timers[0][0](); await settle();")
    assert page["state"] == "Vortex is not running" and page["look"] == "state off"
