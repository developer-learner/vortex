"""The model list shows each model's context limit (AC-88)."""

from vortex.ui import UI_PAGE


def _function(name: str) -> str:
    marker = "\n  function "
    start = UI_PAGE.index(marker + name)
    return UI_PAGE[start:UI_PAGE.index(marker, start + len(marker))]


def test_the_model_list_has_a_sortable_context_column() -> None:
    assert '<th class="sortable" data-col="context">Context</th>' in UI_PAGE
    assert UI_PAGE.index('data-col="size"') < UI_PAGE.index('data-col="context"')
    assert UI_PAGE.index('data-col="context"') < UI_PAGE.index('data-col="endpoint"')
    assert 'col === "context"' in _function("sortValue")


def test_placeholder_rows_span_the_wider_table() -> None:
    assert 'colspan="9"' not in UI_PAGE
    assert UI_PAGE.count('colspan="10"') == 2


def test_the_cell_marks_estimates_and_unknowns() -> None:
    cell = _function("contextCell")
    assert "m.ctx_size" in cell
    assert 'm.ctx_source === "estimated"' in cell
    assert "est." in cell
    assert "unknown" in cell
    assert "contextCell(m)" in _function("renderRows")


def test_sizes_are_shortened_in_thousands_and_millions() -> None:
    label = _function("contextLabel")
    assert '"K"' in label
    assert '"M"' in label
    assert "contextLabel(" in _function("contextCell")


def test_whole_millions_carry_no_decimal() -> None:
    """1048576 reads "1M", not "1.0M": the rounded text goes back through Number."""
    label = _function("contextLabel")
    assert "toFixed(1)" not in label or "Number(" in label
