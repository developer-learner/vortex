"""The parts of the Live Speed side (AC-130)."""

from vortex.live_ui import LIVE_CSS, LIVE_SWITCH, LIVE_VIEW


def test_the_switch_names_both_sides_and_the_view_starts_hidden() -> None:
    assert LIVE_SWITCH.index(">Test Speed<") < LIVE_SWITCH.index(">Live Speed<")
    assert 'role="switch"' in LIVE_SWITCH and 'id="viewname">Best picks<' in LIVE_SWITCH
    assert LIVE_VIEW.startswith('  <div id="liveview" style="display:none">')
    assert LIVE_VIEW.count("<div") == LIVE_VIEW.count("</div>")
    assert LIVE_CSS.count("{") == LIVE_CSS.count("}")
