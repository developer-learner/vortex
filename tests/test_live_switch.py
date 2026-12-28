"""The switch on the page, and asking for speeds (AC-131)."""

from vortex.live_switch import LIVE_SWITCH_JS


def test_the_switch_sends_its_side_and_the_page_asks_every_second() -> None:
    assert LIVE_SWITCH_JS.count('"/api/live-speed"') == 1
    assert "JSON.stringify({ on: !liveOn })" in LIVE_SWITCH_JS
    assert "setInterval(pollLive, 1000);" in LIVE_SWITCH_JS
