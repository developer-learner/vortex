"""The models table fits beside the page's edge (AC-132)."""

from vortex.ui_model_style import MODEL_CELLS_CSS


def test_the_cells_leave_room_for_the_last_column() -> None:
    assert "#modelhead th, #rows td { padding: 8px 7px; }" in MODEL_CELLS_CSS


def test_the_name_leaves_room_for_the_thinking_switch() -> None:
    assert "#rows td.model { min-width: 190px; }" in MODEL_CELLS_CSS
