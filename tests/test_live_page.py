"""The Speed page: one switch between Test Speed and Live Speed (AC-130, AC-131).

The build sandbox has no node: there only the page's text is checked. The Mac
has node and runs the page's real script against a stand-in page.
"""

from __future__ import annotations

import functools
import json
import re
import shutil
import subprocess
from collections.abc import Callable

from vortex.live_page import LIVE_PAGE_JS
from vortex.live_script import LIVE_JS
from vortex.live_switch import LIVE_SWITCH_JS
from vortex.live_ui import LIVE_CSS, LIVE_SWITCH, LIVE_VIEW

from vortex.speed_ui import SPEED_PAGE

NODE = shutil.which("node")
STAND_IN = r"""
var parts = {}, timers = [], sent = [], asked = [], broken = false;
function part(id) {
  if (!parts[id]) parts[id] = {id: id, innerHTML: "", textContent: "", style: {}, on: {}, attrs: {},
    classList: {toggle: function () {}}, addEventListener: function (k, f) { this.on[k] = f; },
    setAttribute: function (k, v) { this.attrs[k] = v; }, getAttribute: function (k) { return this.attrs[k]; }};
  return parts[id];
}
var document = {hidden: false, getElementById: part, querySelector: part, querySelectorAll: function () { return []; }};
var localStorage = {getItem: function () { return null; }, setItem: function () {}};
function setInterval(f, ms) { timers.push([f, ms]); }
function fetch(url, options) {
  asked.push(url);
  if (options) { sent.push([url, options.method, JSON.parse(options.body)]); if (!broken) LIVE.on = sent[sent.length - 1][2].on; }
  var body = url === "/api/live-speed" ? (options ? {on: LIVE.on} : {on: LIVE.on, models: LIVE.on ? LIVE.models : []})
    : {max_models: 3, running: false, models: []};
  return Promise.resolve({ok: !broken, status: broken ? 500 : 200, json: function () { return Promise.resolve(JSON.parse(JSON.stringify(body))); }});
}
function settle() { return new Promise(function (done) { setTimeout(done, 5); }); }
function flip() { part("liveswitch").on.click(); return settle(); }
function sort(col) { part("livehead").on.click({target: {closest: function () { return {getAttribute: function () { return col; }}; }}}); }
function look() { return {name: part("viewname").textContent, live: part("liveview").style.display,
  test: part("testview").style.display, on: part("liveswitch").attrs["aria-checked"],
  head: part("livehead").innerHTML, rows: part("liverows").innerHTML, error: part("error").textContent}; }
"""


def with_node(test: Callable[[], None]) -> Callable[[], None]:
    """Without node there is no script to run, and the test has nothing to say."""
    return test if NODE else functools.wraps(test)(lambda: None)


def show(on: bool, models: list[dict], steps: str = "") -> dict:
    script = SPEED_PAGE.split("<script>")[1].split("</script>")[0]
    program = (f"var LIVE = {json.dumps({'on': on, 'models': models})};{STAND_IN}{script}\n"
               f"(async function () {{ var out = {{}}; await settle(); {steps}\n"
               "console.log(JSON.stringify(Object.assign(look(), out))); })();")
    done = subprocess.run([str(NODE), "-"], input=program, capture_output=True, text=True, check=False, timeout=30)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def speed(tps: float, answers: int = 5, about: bool = False) -> dict:
    return {"tps": tps, "answers": answers, "about": about}


def model(public_id: str, **more: object) -> dict:
    return {"public_id": public_id, "display_name": public_id.upper(), "quant": "4-bit", "runtime": "omlx",
            "ram_gb": 20.0, "loaded": False, "jobs": 0, "now": None, "today": None, "week": None,
            "all_time": None, "sharing": None, "first_word_s": None, **more}


def cells(html: str, row: int = 0) -> list[str]:
    found = re.findall(r"<td[^>]*>(.*?)</td>", html.split("</tr>")[row])
    return [" ".join(re.sub(r"<[^>]+>", " ", c).split()) for c in found]


def order(html: str) -> list[str]:
    return [cells(html, i)[0].split()[1] for i in range(html.count("<tr>"))]


def test_the_page_has_one_switch_between_two_sides() -> None:
    assert SPEED_PAGE.count('role="switch"') == 1 and LIVE_SWITCH in SPEED_PAGE
    assert LIVE_SWITCH.index(">Test Speed<") < LIVE_SWITCH.index(">Live Speed<")
    assert LIVE_CSS in SPEED_PAGE and LIVE_VIEW in SPEED_PAGE
    assert LIVE_JS + LIVE_PAGE_JS + LIVE_SWITCH_JS in SPEED_PAGE
    test_side = SPEED_PAGE[SPEED_PAGE.index('id="testview"'):SPEED_PAGE.index("</main>")]
    for kept in ('id="picks"', 'id="testsel"', 'id="rows"', 'data-col="multi"', "Four at once", "Don't run a speed test"):
        assert kept in test_side
    assert "7 days" not in test_side


@with_node
def test_live_speed_shows_now_and_every_average_in_one_table() -> None:
    page = show(True, [model("m1", loaded=True, jobs=1, now=182.4, today=speed(179.2, 84), week=speed(176, 1204),
                             all_time=speed(9.5, 1), sharing=speed(94, 9, True), first_word_s=0.2)])
    assert (page["live"], page["test"], page["on"], page["name"]) == ("block", "none", "true", "Live speed on real work")
    assert re.findall(r'data-live="\w+">([^<]+)', page["head"]) == [
        "Model", "Quant · runtime", "RAM", "Now", "Today", "7 days", "All time", "Sharing", "First word"]
    assert cells(page["rows"]) == ["M1 m1", "4-bit · omlx", "20 GiB", "182 answering 1 job", "179 84 answers",
                                   "176 1,204 answers", "9.5 1 answer", "~94 9 answers", "0.2 s"]


@with_node
def test_a_quiet_or_starting_model_says_so() -> None:
    page = show(True, [model("a", loaded=True), model("b", all_time=speed(5)), model("c", jobs=2)])
    now = {row.split()[1]: cells(page["rows"], i)[3] for i, row in enumerate(cells(page["rows"], n)[0] for n in range(3))}
    assert now == {"a": "idle", "b": "not loaded", "c": "… answering 2 jobs, each"}
    assert cells(page["rows"])[4:] == ["—"] * 5
    assert "Nothing measured yet" in show(True, [])["rows"]


@with_node
def test_models_in_use_come_first_and_a_click_sorts() -> None:
    models = [model("slow", all_time=speed(10)), model("fast", all_time=speed(90)),
              model("none"), model("busy", loaded=True, all_time=speed(50))]
    page = show(True, models, 'sort("all_time"); out.down = look().rows; sort("all_time"); out.up = look().rows;'
                              'sort("display_name"); out.name = look().rows;')
    assert order(show(True, models)["rows"]) == ["busy", "fast", "slow", "none"]
    assert order(page["down"]) == ["fast", "busy", "slow", "none"]
    assert order(page["up"]) == ["slow", "busy", "fast", "none"]
    assert order(page["name"]) == ["busy", "fast", "none", "slow"]


@with_node
def test_the_switch_changes_the_side_and_the_measuring() -> None:
    page = show(False, [model("m1", loaded=True)], "out.before = look(); await flip(); out.after = look(); await flip(); out.sent = sent;")
    before, after = page["before"], page["after"]
    assert (before["live"], before["test"], before["on"], before["name"]) == ("none", "block", "false", "Best picks")
    assert (after["live"], after["test"], after["on"]) == ("block", "none", "true") and "M1" in after["rows"]
    assert (page["live"], page["test"]) == ("none", "block")
    assert page["sent"] == [["/api/live-speed", "POST", {"on": True}], ["/api/live-speed", "POST", {"on": False}]]


@with_node
def test_a_switch_that_fails_says_so_and_stays() -> None:
    page = show(False, [], "broken = true; await flip();")
    assert page["error"].startswith("The switch did not work") and page["on"] == "false"


@with_node
def test_live_speed_asks_every_second_and_leaves_the_test_side_alone() -> None:
    page = show(True, [], "out.every = timers.map(function (t) { return t[1]; }); asked = [];"
                          "timers.forEach(function (t) { t[0](); }); out.asked = asked.slice(); asked = [];"
                          "document.hidden = true; timers.forEach(function (t) { t[0](); }); out.hidden = asked;")
    assert page["every"] == [2000, 1000]
    assert page["asked"] == ["/api/live-speed"] and page["hidden"] == []


@with_node
def test_names_are_shown_as_text() -> None:
    page = show(True, [model("m1", display_name="<img src=x>", quant="<b>", loaded=True)])
    assert "<img" not in page["rows"] and "&lt;img" in page["rows"]
