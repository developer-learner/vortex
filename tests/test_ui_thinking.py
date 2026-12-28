"""The thinking switch in the model list (AC-134, AC-137)."""

from __future__ import annotations

import re

from vortex.ui_thinking import THINKING_CSS, THINKING_JS

from tests.page_run import cells, model, run
from tests.test_ui_context import _function
from vortex.ui import UI_PAGE

FETCH = """
var sent = [], answer = [];
fetch = function (url, options) {
  if (options && options.method === "POST") {
    sent.push([url, JSON.parse(options.body)]);
    return new Promise(function (done, fail) { answer = [done, fail]; });
  }
  return Promise.resolve({ok: true, status: 200, json: function () {
    return Promise.resolve({entries: MODELS, rejected: [], loaded: [], models: [], wrappers: []}); }});
};
function press(checked) {
  click("button[data-act]", {"data-act": "thinking", "data-id": "m1", "aria-checked": checked});
}
"""


def _cell(html: str, row: int = 0) -> str:
    return cells(html, row)[10]


def _state(html: str, row: int = 0) -> tuple[str, str, bool]:
    """What the switch says to a screen reader, what it says in words, and whether it can be pressed."""
    cell = _cell(html, row)
    found = re.search('aria-checked="([a-z]+)"', cell)
    assert found and cell.count("<button") == 1 and 'role="switch"' in cell
    return found[1], re.sub("<[^>]*>", "", cell).strip(), re.search(r"\sdisabled", cell) is None


def test_the_switch_has_its_own_look_for_every_state() -> None:
    for rule in (".tk {", ".tk i {", ".tk[aria-checked=true]", ".tk:hover:not(:disabled)", ".tk:focus-visible", ".tk:disabled"):
        assert rule in THINKING_CSS, rule
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|rgba?\(", THINKING_CSS), "only the page's own colours"
    assert "var(--ok)" in THINKING_CSS and THINKING_CSS.endswith("}\n")


def test_the_script_has_the_cell_and_the_switch() -> None:
    for name in ("function thinkingCell(m)", "function setThinking(id, on)"):
        assert THINKING_JS.count("\n  " + name) == 1, name
    assert THINKING_JS.endswith("\n") and "\\\n" not in THINKING_JS, "the next function starts its own line"
    assert re.search(r"""JSON\.stringify\(\{\s*["']?on["']?\s*:\s*on\s*\}\)""", THINKING_JS), "what the route takes"
    assert "/thinking" in THINKING_JS and "encodeURIComponent(id)" in THINKING_JS


def test_the_page_has_the_switch_in_its_list() -> None:
    assert THINKING_CSS in UI_PAGE and THINKING_JS in UI_PAGE
    assert "thinkingCell(m)" in _function("renderRows")
    assert "setThinking(id, " in UI_PAGE.split('getElementById("rows").addEventListener')[1]
    head = UI_PAGE.split('<thead id="modelhead">')[1].split("</thead>")[0]
    assert re.search("<th [^>]*title=[^>]*>Thinking</th>", head)


def test_each_row_shows_its_own_switch_loaded_or_not() -> None:
    shown = run([model("a", "ready", thinking=True), model("b", thinking=False), model('c"<x', thinking=False)])
    if shown:
        assert _state(shown["rows"], 0) == ("true", "On", True)
        assert _state(shown["rows"], 1) == ("false", "Off", True)
        assert 'data-id="b"' in _cell(shown["rows"], 1) and 'c"<x' not in _cell(shown["rows"], 2)


def test_a_press_shows_at_once_and_is_sent() -> None:
    shown = run([model(thinking=True)], FETCH + """press("true"); out.waiting = rows();
        repeats.forEach(function (again) { again(); }); await settle(); await settle(); out.polled = rows();
        MODELS[0].thinking = false;
        answer[0]({ok: true, status: 200, json: function () {
          return Promise.resolve({public_id: "m1", thinking: false}); }});
        await settle(); await settle(); await settle(); out.sent = sent;""")
    if shown:
        assert shown["sent"] == [["/api/models/m1/thinking", {"on": False}]]
        assert _state(shown["waiting"]) == _state(shown["polled"]) == ("false", "Off", False)
        assert _state(shown["rows"]) == ("false", "Off", True)


def test_a_switch_that_fails_goes_back_and_says_so() -> None:
    for how in ('answer[0]({ok: false, status: 500, json: function () { return Promise.resolve({}); }});',
                'answer[1](new Error("no connection"));'):
        shown = run([model(thinking=False)], FETCH + f"""press("false"); out.waiting = rows(); {how}
            await settle(); await settle(); await settle(); out.said = part("uierror").textContent;""")
        if shown:
            assert _state(shown["waiting"]) == ("true", "On", False)
            assert _state(shown["rows"]) == ("false", "Off", True)
            assert "Thinking" in shown["said"]
