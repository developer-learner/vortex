"""Runs the banner's own script against a stand-in page and a stand-in Vortex."""

from __future__ import annotations

import functools
import json
import shutil
import subprocess
from collections.abc import Callable

NODE = shutil.which("node")
STAND_IN = r"""
var parts = {}, timers = [], sent = [], asked = [], waits = [], reloads = 0;
function part(id) {
  if (!parts[id]) parts[id] = {id: id, textContent: "", className: "", disabled: false, style: {}, on: {},
    addEventListener: function (k, f) { this.on[k] = f; }};
  return parts[id];
}
var document = {getElementById: part}, location = {reload: function () { reloads += 1; }};
var wait = setTimeout;
function setInterval(f, ms) { timers.push([f, ms]); }
setTimeout = function (f) { waits.push(f); };
function confirm(words) { asked.push(words); return SAYS; }
function fetch(url, options) {
  if (options) sent.push([url, options.method]);
  if (DOWN) return Promise.reject(new Error("down"));
  return Promise.resolve({ok: CODE === 200, status: CODE, json: function () { return Promise.resolve(STATUS); }});
}
function settle() { return new Promise(function (done) { wait(done, 5); }); }
function click(id) { part(id).on.click.call(part(id)); return settle(); }
async function step() { waits.splice(0).forEach(function (f) { f(); }); await settle(); }
"""


def with_node(test: Callable[..., None]) -> Callable[..., None]:
    """Without node there is no script to run, and the test has nothing to say."""
    return test if NODE else functools.wraps(test)(lambda **_: None)


def run(script: str, steps: str = "", loaded: int = 1, says: bool = True) -> dict:
    status = {"ram_used_gb": 70.6, "ram_total_gb": 128.0, "loaded": [{"id": "a"}] * loaded}
    program = (f"var STATUS = {json.dumps(status)}, SAYS = {json.dumps(says)}, CODE = 200, DOWN = false;{STAND_IN}{script}\n"
               f"(async function () {{ var out = {{}}; await settle(); {steps}\n"
               "console.log(JSON.stringify(Object.assign({state: part('bannerstate').textContent,"
               "look: part('bannerstate').className, error: part('bannererror').textContent, sent: sent, asked: asked,"
               "busy: part('restartvortex').disabled, reloads: reloads}, out))); })();")
    done = subprocess.run([str(NODE), "-"], input=program, capture_output=True, text=True, check=False, timeout=30)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)
