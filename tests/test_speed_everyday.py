"""The Speed page tells old test results from new ones (AC-140).

The page's real script runs with node against the stand-in of test_live_page;
without node only the page's text is checked.
"""

from __future__ import annotations

import json
import re
import subprocess

from tests import test_live_page as stand_in
from vortex.speed_ui import SPEED_PAGE


def row(public_id: str, single: float | None, tasks: str | None = "everyday") -> dict:
    result = None if single is None else {"single_tps": single, "multi_tps": single * 2,
                                          "first_token_s": 10 / single, "tested_at": "2026-12-28 10:00"}
    if result is not None and tasks:
        result["tasks"] = tasks
    return {"public_id": public_id, "display_name": public_id.upper(), "quant": "4-bit", "runtime": "omlx",
            "ram_estimate_gb": 20.0, "state": "unloaded", "result": result, "run_status": None, "run_message": ""}


def show(rows: list[dict], sort: str = "") -> dict:
    script = SPEED_PAGE.split("<script>")[1].split("</script>")[0]
    place = stand_in.STAND_IN.replace("running: false, models: []", "running: false, models: ROWS")
    assert "models: ROWS" in place
    click = (f"part('testhead').on.click({{target: {{closest: function () {{ return "
             f"{{getAttribute: function () {{ return '{sort}'; }}}}; }}}}}});" if sort else "")
    program = (f"var LIVE = {{on: false, models: []}}, ROWS = {json.dumps(rows)};{place}{script}\n"
               f"(async function () {{ await settle(); {click}"
               "console.log(JSON.stringify({rows: part('rows').innerHTML, picks: part('picks').innerHTML})); })();")
    done = subprocess.run([str(stand_in.NODE), "-"], input=program, capture_output=True, text=True, check=False, timeout=30)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def order(html: str) -> list[str]:
    return re.findall(r'data-id="([^"]+)"', html)


def test_the_page_explains_the_tasks_and_the_mark() -> None:
    text = " ".join(SPEED_PAGE.split())
    assert "fixed prompt" not in text and "everyday tasks" in text
    assert "res.tasks" in SPEED_PAGE and "old test" in SPEED_PAGE
    assert re.search(r"\.old\b[^{]*\{", SPEED_PAGE), "old numbers need their own look"


def test_no_quote_ends_a_piece_of_the_table_too_early() -> None:
    """Python drops the backslash of an escaped quote, and the browser then sees the
    text end in the middle of a tag: the whole script stops (AC-140)."""
    script = SPEED_PAGE.split("<script>")[1].split("</script>")[0]
    assert not re.search(r'"<[a-z]+ [a-z-]+="', script)


def test_a_click_on_the_test_tables_own_head_sorts_it() -> None:
    """The page has two tables; the click must be heard on the head of the Test
    Speed table, not on the first head of the page, which is Live Speed (AC-140)."""
    side = SPEED_PAGE[SPEED_PAGE.index('id="testview"'):]
    assert SPEED_PAGE.count('<thead id="testhead">') == 1 and '<thead id="testhead">' in side
    assert 'querySelector("thead")' not in SPEED_PAGE and 'getElementById("testhead")' in SPEED_PAGE


@stand_in.with_node
def test_bars_share_one_scale() -> None:
    """The longest bar is the highest speed in the table, old or new (AC-140)."""
    html = show([row("new", 100), row("old", 200, None)])["rows"]
    assert re.findall(r"width:(\d+)%", html) == ["50", "50", "100", "100"]


@stand_in.with_node
def test_only_old_results_are_marked() -> None:
    html = show([row("new", 100), row("old", 200, None), row("none", None)])["rows"]
    new, old, none = html.split("</tr>")[:3]
    assert "old test" in old and "old test" not in new and "old test" not in none
    assert len(re.findall(r'class="(?:[^"]* )?old(?: [^"]*)?"', old)) >= 3, "all three speeds are dimmed"
    assert not re.search(r'class="(?:[^"]* )?old(?: [^"]*)?"', new + none)
    assert "200" in old, "an old number stays readable"


@stand_in.with_node
def test_best_picks_use_new_results_only() -> None:
    picks = show([row("slow", 50), row("quick", 100), row("old", 900, None)])["picks"]
    assert picks.count("QUICK") == 3 and "OLD" not in picks and "SLOW" not in picks
    assert show([row("old", 900, None)])["picks"].count("no model tested yet") == 3


@stand_in.with_node
def test_old_results_sort_after_new_ones_both_ways() -> None:
    rows = [row("old-b", 300, None), row("none", None), row("a", 50), row("old-a", 900, None), row("b", 100)]
    assert order(show(rows, "single")["rows"]) == ["b", "a", "old-a", "old-b", "none"]
    assert order(show(rows, "first")["rows"]) == ["b", "a", "old-a", "old-b", "none"]
    assert order(show(rows, "model")["rows"]) == ["a", "b", "none", "old-a", "old-b"]
