"""Frozen suite v54: the dashboard shows set-aside catalog rows (AC-71).

Static content-contract checks on the locked UI_PAGE surface, in the style of
tests/test_ui_catalog_add.py. The renderer's region runs from its definition
to the next 900 characters.
"""

from __future__ import annotations

import re

from vortex.ui import UI_PAGE

RENDERER = "function renderRejected(list)"


def _region(anchor: str, size: int = 900) -> str:
    assert anchor in UI_PAGE, f"missing {anchor!r}"
    i = UI_PAGE.index(anchor)
    return UI_PAGE[i:i + size]


def test_page_has_a_hidden_rejected_section() -> None:
    """One container, hidden until there is something to show (AC-71)."""
    assert UI_PAGE.count('id="rejectedrows"') == 1
    i = UI_PAGE.index('id="rejectedrows"')
    tag = UI_PAGE[UI_PAGE.rindex("<", 0, i):UI_PAGE.index(">", i)]
    assert "hidden" in tag, "the section starts hidden"


def test_renderer_titles_and_lists_each_row_escaped() -> None:
    """Title, public id or 'whole file', and the reason, all escaped (AC-71)."""
    region = _region(RENDERER)
    assert 'getElementById("rejectedrows")' in region
    assert "Not loaded from catalog.local.json" in region
    assert "esc(rj.reason)" in region
    assert "esc(rj.public_id" in region
    assert '"whole file"' in region


def test_renderer_hides_the_section_when_the_list_is_empty() -> None:
    region = _region(RENDERER)
    assert ".hidden = true" in region
    assert ".hidden = false" in region


def test_catalog_poll_feeds_the_renderer() -> None:
    """The /api/catalog response's rejected list reaches the renderer (AC-70, AC-71)."""
    assert UI_PAGE.count("renderRejected(") >= 2, "defined and called"
    assert re.search(r"renderRejected\(\s*[A-Za-z_]+\.rejected\s*\)", UI_PAGE), (
        "call renderRejected with the catalog response's .rejected list")
