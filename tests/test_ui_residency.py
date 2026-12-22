"""The model list shows a dropped model (AC-95)."""

from tests.test_ui_context import _function
from vortex.ui import UI_PAGE


def test_a_dropped_model_does_not_read_loaded() -> None:
    rows = _function("renderRows")
    assert "m.in_memory === false" in rows
    assert '"dropped"' in rows
    assert "reloads on the next message if there is room" in rows
    assert ".status-dot.dropped" in UI_PAGE
    assert 'var loaded = m.state === "ready";' in rows, "it can still be unloaded"
