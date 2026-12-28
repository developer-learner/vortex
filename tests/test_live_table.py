"""Drawing the Live Speed table (AC-130)."""

from vortex.live_page import LIVE_PAGE_JS


def test_the_table_is_drawn_and_sorted_by_its_heads() -> None:
    for part in ("function drawLive()", 'el("livehead").addEventListener("click"', "Nothing measured yet"):
        assert LIVE_PAGE_JS.count(part) == 1
