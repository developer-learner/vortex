"""The model list shows a dropped model (AC-95, AC-97)."""

from tests.test_ui_context import _function
from vortex.ui import UI_PAGE


def test_a_dropped_model_does_not_read_loaded() -> None:
    assert "m.in_memory === false" in _function("shownState")
    cell = _function("nameCell")
    assert "'dropped'" in cell.replace('"', "'")
    assert "reloads on the next message if there is room" in cell
    assert ".status-dot.dropped" in UI_PAGE
    assert 'var loaded = m.state === "ready";' in _function("renderRows"), "it can still be unloaded"
