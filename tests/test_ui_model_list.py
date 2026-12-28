"""The model list: state dot, loaded first, endpoint copy, Last used, Added (AC-96..AC-101)."""

from __future__ import annotations

import re
import time

from tests import page_run
from tests.test_ui_context import _function
from vortex.ui import UI_PAGE

cells, model, order, run = page_run.cells, page_run.model, page_run.order, page_run.run

HEADINGS = ["Model", "Publisher", "Quant", "Runtime", "Extras", "Size", "Context",
            "Endpoint", "Last used", "Added", "Thinking", "Actions"]
DAY = 86400


def test_the_columns_and_their_order() -> None:
    head = UI_PAGE.split('<thead id="modelhead">')[1].split("</thead>")[0]
    assert re.findall(r"<th[^>]*>([^<]+)</th>", head) == HEADINGS
    assert 'data-col="used"' in head and 'data-col="added"' in head and 'data-col="status"' not in head
    shown = run([model()])
    if shown:
        assert len(cells(shown["rows"])) == len(HEADINGS)


def test_a_dot_beside_the_name_tells_the_state() -> None:
    cell = _function("nameCell")
    assert "status-dot" in cell and "aria-label" in cell and "nameCell(" in _function("renderRows")
    for style in ("loaded", "loading", "dropped", "idle"):
        assert f".status-dot.{style}" in UI_PAGE
    for state, memory, word in (("ready", True, "loaded"), ("ready", None, "loaded"), ("ready", False, "dropped"),
                                ("loading", None, "loading"), ("unloading", None, "unloading"),
                                ("unloaded", None, "idle"), ("failed", None, "idle")):
        shown = run([model(state=state, in_memory=memory, display_name="Nice <name>")])
        if shown:
            name = cells(shown["rows"])[0]
            assert f'class="status-dot {word}' in name and f'aria-label="{word}"' in name, state
            assert ("reloads on the next message" in name) == (word == "dropped")
            assert "Nice &lt;name&gt;" in name and '<span class="model-id">m1</span>' in name


def test_progress_shows_where_the_button_was_clicked() -> None:
    assert ".blink {" in UI_PAGE and "phase" in _function("nameCell")
    for state, words, blinks in (("loading", "loading…", False), ("unloading", "unloading…", True)):
        shown = run([model(state=state)])
        if shown:
            row = cells(shown["rows"])
            assert words in row[-1] and "data-act" not in row[-1]
            assert ("blink" in row[0], "blink" in row[-1]) == (blinks, blinks)
    for state, act in (("ready", "unload"), ("unloaded", "load")):
        shown = run([model(state=state)])
        if shown:
            assert f'data-act="{act}"' in cells(shown["rows"])[-1] and "blink" not in shown["rows"]


def test_the_clicked_row_changes_before_the_server_list_does() -> None:
    assert "nameCell(" in _function("renderRows") and "markPending(" in _function("renderRows")
    for state, act in (("ready", "unload"), ("unloaded", "load")):
        shown = run([model(state=state)],
                    f'click("button[data-act]", {{"data-act": "{act}", "data-id": "m1"}}); await settle(); await settle();')
        if shown:
            assert f"{act}ing…" in cells(shown["rows"])[-1]


def test_loaded_models_come_first_whatever_the_sort() -> None:
    assert "unloading" in _function("sortModels") and '"ready"' in _function("sortModels")
    models = [model("a", ram_estimate_gb=1), model("b", "ready", ram_estimate_gb=9), model("c", ram_estimate_gb=5),
              model("d", "unloading", ram_estimate_gb=3), model("e", "loading", ram_estimate_gb=2),
              model("f", "ready", in_memory=False, ram_estimate_gb=4)]
    shown = run(models, 'out.first = rows(); sort("size"); out.up = rows(); sort("size"); out.down = rows();')
    if shown:
        assert order(shown["first"]) == ["b", "d", "f", "a", "c", "e"]
        assert order(shown["up"]) == ["d", "f", "b", "a", "e", "c"]
        assert order(shown["down"]) == ["b", "f", "d", "c", "e", "a"]


def test_dates_sort_newest_first_and_blanks_stay_last() -> None:
    sort = _function("sortValue")
    assert '"used"' in sort and '"added"' in sort
    models = [model("none"), model("old", added_on="2025-12-31", last_used=5),
              model("new", added_on="2026-02-01", last_used=90)]
    for col in ("added", "used"):
        shown = run(models, f'sort("{col}"); out.one = rows(); sort("{col}");')
        if shown:
            assert order(shown["one"]) == ["new", "old", "none"]
            assert order(shown["rows"]) == ["old", "new", "none"]


def test_the_endpoint_box_shows_the_port_and_copies_the_address() -> None:
    cell = _function("endpointCell")
    assert "data-copy" in cell and "aria-label" in cell and "endpointCell(m)" in _function("renderRows")
    assert "button.port.copied" in UI_PAGE and "copied ✓" not in UI_PAGE
    url = "http://localhost:8201/v1/chat/completions"
    shown = run([model(state="ready"), model("off")],
                f'var marks = []; click("button[data-copy]", {{"data-copy": "{url}"}}, marks); await settle();'
                "out.copied = copied; out.on = marks.slice(); timers.forEach(function (t) { t(); }); out.marks = marks;")
    if shown:
        box = cells(shown["rows"])[7]
        assert f'data-copy="{url}"' in box and f'aria-label="Copy endpoint: {url}"' in box
        assert re.sub("<[^>]*>", "", box) == "8201" and "<svg" in box
        assert "—" in cells(shown["rows"], 1)[7] and "button" not in cells(shown["rows"], 1)[7]
        assert shown["copied"] == [url]
        assert shown["on"] == ["+copied"] and shown["marks"] == ["+copied", "-copied"]


def test_added_shows_a_short_date_with_the_year() -> None:
    assert "m.added_on" in _function("addedCell") and "addedCell(m)" in _function("renderRows")
    for on, approx, want in (("2026-08-16", False, "16 Aug ’26"), ("2026-12-04", True, "~4 Dec ’26"),
                             ("2027-01-01", False, "1 Jan ’27"), (None, False, "—")):
        shown = run([model(added_on=on, added_approx=approx)])
        if shown:
            cell = cells(shown["rows"])[9]
            assert re.sub("<[^>]*>", "", cell) == want
            assert ("Approximate" in cell) == approx


def test_last_used_counts_back_and_then_shows_the_date() -> None:
    assert "m.last_used" in _function("usedCell") and "usedCell(m)" in _function("renderRows")
    now = time.time()
    for ago, want in ((0, "just now"), (-30, "just now"), (59, "just now"), (4 * 60 + 5, "4m ago"),
                      (3 * 3600 + 5, "3h ago"), (6 * DAY + 5, "6d ago"), (30 * DAY - 5, "29d ago")):
        shown = run([model(last_used=now - ago)])
        if shown:
            assert re.sub("<[^>]*>", "", cells(shown["rows"])[8]) == want
    old = time.localtime(now - 45 * DAY)
    shown = run([model(last_used=now - 45 * DAY), model("never")])
    if shown:
        assert cells(shown["rows"])[8] == f"{old.tm_mday} {time.strftime('%b ’%y', old)}"
        assert re.sub("<[^>]*>", "", cells(shown["rows"], 1)[8]) == "—"


def test_an_estimated_context_is_marked_with_a_tilde() -> None:
    assert "~" in _function("contextCell") and "est." not in _function("contextCell")
    assert "Estimated, not confirmed by a running server" in _function("contextCell")
    for source, want in (("estimated", "~262K"), ("reported", "262K")):
        shown = run([model(ctx_size=262144, ctx_source=source)])
        if shown:
            cell = cells(shown["rows"])[6]
            assert re.sub("<[^>]*>", "", cell) == want
            assert ("Estimated, not confirmed" in cell) == (source == "estimated")
