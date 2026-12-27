"""The parts of the Engine updates panel (v80)."""

from vortex.engine_ui import ENGINE_CSS, ENGINE_SECTION


def test_the_panel_has_its_parts() -> None:
    for text in ("Engine updates", "Current", "Latest", "Status", ">Scan<", "Update selected", "Stop waiting"):
        assert text in ENGINE_SECTION
    for part in ("engineupdates", "engineall", "enginerows", "enginescan", "engineupdate", "enginecancel", "enginenote"):
        assert ENGINE_SECTION.count(f'id="{part}"') == 1
    assert ENGINE_SECTION.startswith('  <section id="engineupdates">') and ENGINE_SECTION.endswith("</section>\n")
    assert '<th id="enginetick" class="tick" hidden>' in ENGINE_SECTION
    assert '<button id="engineupdate" hidden disabled>' in ENGINE_SECTION
    places = [ENGINE_SECTION.index(text) for text in (">Current<", ">Latest<", 'id="engineall"', ">Status<")]
    assert places == sorted(places)
    for look in (".newer", ".updated", ".waiting", ".failed"):
        assert look in ENGINE_CSS
