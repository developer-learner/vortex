"""Runs the dashboard's real script against a stand-in page, with node.

The build sandbox has no node: `run` returns None there, and a test then checks
the page's text only. The Mac and the online checks have node and check both.
"""

from __future__ import annotations

import json
import shutil
import subprocess

from vortex.ui import UI_PAGE

NODE = shutil.which("node")

STAND_IN = r"""
var parts = {}, copied = [], timers = [], repeats = [];
function part(id) {
  if (!parts[id]) parts[id] = {id: id, innerHTML: "", textContent: "", style: {}, dataset: {}, on: {},
    classList: {add: function () {}, remove: function () {}, toggle: function () {}},
    addEventListener: function (kind, act) { this.on[kind] = act; },
    querySelectorAll: function () { return []; }, querySelector: function () { return null; },
    setAttribute: function () {}, removeAttribute: function () {}, getAttribute: function () { return null; }};
  return parts[id];
}
var document = {getElementById: part, addEventListener: function (kind, act) { part("document").on[kind] = act; },
  querySelectorAll: function () { return []; }, querySelector: function () { return null; }};
var stored = {}, localStorage = {getItem: function (k) { return stored[k] || null; },
  setItem: function (k, v) { stored[k] = v; }};
var window = {addEventListener: function () {}, location: {}};
Object.defineProperty(globalThis, "navigator", {configurable: true, value: {clipboard: {
  writeText: function (t) { copied.push(t); return Promise.resolve(); }}}});
function confirm() { return true; }
function setInterval(act) { repeats.push(act); return 0; }
function setTimeout(act) { timers.push(act); return 0; }
function fetch(url, options) {
  var answer = String(url).indexOf("/api/catalog") === 0 ? {entries: MODELS, rejected: []}
    : options && options.method === "POST" ? {operation: "op1", model: "x"}
    : {loaded: [], entries: [], models: [], wrappers: [], state: "running"};
  return Promise.resolve({ok: true, status: 200, json: function () { return Promise.resolve(answer); }});
}
function target(kind, attributes, marks) {
  return {closest: function (s) { return s.indexOf(kind) === 0 ? this : null; },
    getAttribute: function (n) { return n in attributes ? attributes[n] : null; },
    classList: {add: function (c) { marks.push("+" + c); }, remove: function (c) { marks.push("-" + c); }}};
}
function settle() { return new Promise(function (done) { setImmediate(done); }); }
function rows() { return part("rows").innerHTML; }
function sort(col) { part("modelhead").on.click({target: target("th.sortable", {"data-col": col}, [])}); }
function click(kind, attributes, marks) {
  var event = {target: target(kind, attributes, marks || [])};
  ["rows", "document"].forEach(function (id) { if (part(id).on.click) part(id).on.click(event); });
}
"""


def run(models: list[dict], steps: str = "") -> dict | None:
    """Show `models`, do `steps` (JavaScript that may set `out`), return `out` with the rows."""
    if NODE is None:
        return None
    script = UI_PAGE.split("<script>")[1].split("</script>")[0]
    program = (
        f"var MODELS = {json.dumps(models)};{STAND_IN}{script}\n"
        "(async function () { var out = {}; await settle(); await settle();\n"
        f"{steps}\nout.rows = rows(); console.log(JSON.stringify(out)); process.exit(0); }})();"
    )
    done = subprocess.run([NODE, "-"], input=program, capture_output=True, text=True, check=False, timeout=30)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def model(public_id: str = "m1", state: str = "unloaded", **more: object) -> dict:
    return {
        "public_id": public_id, "state": state, "runtime": "omlx", "engine": "omlx", "port": 8201,
        "chat_endpoint": "http://localhost:8201/v1/chat/completions", "in_memory": None,
        "ctx_size": None, "ctx_source": "unknown", "origin": "catalog", "added_on": None,
        "added_approx": False, "last_used": None, **more,
    }


def cells(html: str, row: int = 0) -> list[str]:
    """The cells of one row, as HTML."""
    return [c.split(">", 1)[1].split("</td>")[0] for c in html.split("<tr>")[row + 1].split("<td")[1:]]


def order(html: str) -> list[str]:
    return [r.split('<span class="model-id">')[1].split("<")[0] for r in html.split("<tr>")[1:]]
