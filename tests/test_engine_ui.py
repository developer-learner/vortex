"""The engine-update parts of the Engine wrappers table (v88)."""

from vortex.engine_ui import ENGINE_BUTTONS, ENGINE_CSS, ENGINE_HEAD


def test_the_columns_and_buttons_are_there_and_wait_for_a_scan() -> None:
    parts = [ENGINE_HEAD.index(text) for text in (
        '<th id="enginelatest" hidden>Latest<', '<th id="enginetick" class="tick" hidden>', 'id="engineall"',
        '<th id="enginestatus" hidden>Status<')]
    assert parts == sorted(parts)
    for text in ('<button id="enginescan">Scan for updates<', '<button id="engineupdate" hidden disabled>Update<',
                 '<button id="enginecancel" hidden>Stop waiting<', 'id="enginenote"'):
        assert ENGINE_BUTTONS.count(text) == 1
    assert "white-space: normal" in ENGINE_CSS.split(".words", 1)[1].split("}")[0]
    for look in (".newer", ".updated", ".waiting", ".failed"):
        assert f"#enginewrappers {look}" in ENGINE_CSS
