# ERD-DELTA v92 — one banner on every page

## Changed acceptance criteria

- AC-132: one banner on every page.
- AC-133: Restart and Stop on every page.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/banner_state.py` — NEW: what the banner says.
- `src/vortex/banner_script.py` — NEW: Stop and Restart on every page.
- `src/vortex/banner_ui.py` — NEW: the banner and its look.
- `src/vortex/ui_model_style.py` — EDIT: the models table fits its page.
- `src/vortex/ui.py` — EDIT: the shared banner instead of its own.
- `src/vortex/speed_ui.py` — EDIT: the shared banner instead of its own.

## Test-to-file mapping

* `tests/test_banner_state.py::test_the_words_for_a_missing_vortex_are_there`
    -> `src/vortex/banner_state.py`
* `tests/test_banner_state.py::test_the_banner_says_what_is_loaded`
    -> `src/vortex/banner_state.py`
* `tests/test_banner_state.py::test_the_banner_says_when_vortex_is_gone`
    -> `src/vortex/banner_state.py`
* `tests/test_banner_script.py::test_both_buttons_are_wired`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_script.py::test_stop_and_restart_ask_first`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_script.py::test_stop_stops_and_a_failure_is_shown`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_script.py::test_restart_waits_for_the_new_vortex_and_loads_the_page_again`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_script.py::test_a_restart_that_fails_says_so`
    -> `src/vortex/banner_script.py`
* `tests/test_banner_ui.py::test_only_the_open_tab_differs`
    -> `src/vortex/banner_ui.py`
* `tests/test_banner_ui.py::test_the_banner_stays_in_view_and_never_shifts`
    -> `src/vortex/banner_ui.py`
* `tests/test_models_table_fits.py::test_the_cells_leave_room_for_the_last_column`
    -> `src/vortex/ui_model_style.py`
* `tests/test_banner_on_models.py::test_the_models_page_has_the_shared_banner_once`
    -> `src/vortex/ui.py`
* `tests/test_banner_on_models.py::test_the_models_page_is_as_wide_as_the_banner`
    -> `src/vortex/ui.py`
* `tests/test_banner_on_speed.py::test_the_speed_page_has_the_shared_banner_once`
    -> `src/vortex/speed_ui.py`
* `tests/test_banner_on_speed.py::test_the_speed_page_is_as_wide_as_the_banner`
    -> `src/vortex/speed_ui.py`

## Task DAG

Task order: T1 (src/vortex/banner_state.py) -> T2 (src/vortex/banner_script.py) -> T3 (src/vortex/banner_ui.py) -> T4 (src/vortex/ui_model_style.py) -> T5 (src/vortex/ui.py) -> T6 (src/vortex/speed_ui.py)

`src/vortex/banner_script.py` depends on `src/vortex/banner_state.py`
`src/vortex/banner_ui.py` depends on `src/vortex/banner_script.py`
`src/vortex/ui.py` depends on `src/vortex/banner_ui.py`, `src/vortex/ui_model_style.py`
`src/vortex/speed_ui.py` depends on `src/vortex/banner_ui.py`

## Coder briefs (verbatim)

### T1 — src/vortex/banner_state.py

Create `src/vortex/banner_state.py` with exactly this content:
```python
"""What the banner says on every page: the models loaded, the memory in use, an error."""

__all__ = ["BANNER_STATE_JS"]

BANNER_STATE_JS: str = """  function setError(msg) {
    var box = document.getElementById("bannererror");
    box.textContent = msg;
    box.style.display = msg ? "block" : "none";
  }

  function showState() {
    var el = document.getElementById("bannerstate");
    fetch("/api/status")
      .then(function (r) {
        if (!r.ok) throw new Error("status " + r.status);
        return r.json();
      })
      .then(function (s) {
        var n = s.loaded.length;
        el.className = n ? "state up" : "state";
        el.textContent = (n === 0 ? "no model" : n === 1 ? "1 model" : n + " models") + " loaded · " +
          Math.round(s.ram_used_gb) + " of " + Math.round(s.ram_total_gb) + " GB used";
      })
      .catch(function () {
        el.className = "state off";
        el.textContent = "Vortex is not running";
      });
  }

  showState();
  setInterval(showState, 2000);
"""
```

### T2 — src/vortex/banner_script.py

Create `src/vortex/banner_script.py` with exactly this content:
```python
"""What the banner does on every page: Stop and Restart, and what it says."""

from .banner_state import BANNER_STATE_JS

__all__ = ["BANNER_SCRIPT"]

BANNER_SCRIPT: str = """<script data-banner>
(function () {
""" + BANNER_STATE_JS + """
  document.getElementById("stopvortex").addEventListener("click", function () {
    setError("");
    if (!confirm("Stop Vortex? This unloads all loaded models, freeing their RAM, and shuts down the server.")) return;
    fetch("/api/shutdown", { method: "POST" })
      .then(function (r) {
        if (!r.ok) throw new Error("shutdown " + r.status);
        showState();
      })
      .catch(function (e) { setError("Shutdown failed: " + e.message); });
  });

  document.getElementById("restartvortex").addEventListener("click", function () {
    var btn = this;
    setError("");
    if (!confirm("Restart Vortex? This unloads all loaded models, freeing their RAM, then starts a clean server.")) return;
    btn.disabled = true;
    fetch("/api/restart", { method: "POST" })
      .then(function (r) {
        if (r.status === 409) throw new Error("a load or unload is in progress");
        if (!r.ok) throw new Error("restart " + r.status);
        waitForRestart(btn, 0, false);
      })
      .catch(function (e) { btn.disabled = false; setError("Restart failed: " + e.message); });
  });
  function waitForRestart(btn, tries, wentDown) {
    if (tries > 90) { btn.disabled = false; setError("Restart failed: Vortex did not come back; check the daemon's logs"); return; }
    setTimeout(function () {
      fetch("/api/status")
        .then(function (r) {
          if (r.ok && (wentDown || tries >= 10)) { location.reload(); return; }
          waitForRestart(btn, tries + 1, wentDown);
        })
        .catch(function () { waitForRestart(btn, tries + 1, true); });
    }, 500);
  }
})();
</script>
"""
```

### T3 — src/vortex/banner_ui.py

Create `src/vortex/banner_ui.py` with exactly this content:
```python
"""The banner at the top of every Vortex page: the same on each, so nothing moves."""

from .banner_script import BANNER_SCRIPT
from .tab_icon import ICON_LINK

__all__ = ["BANNER_CSS", "banner"]

_ICON: str = ICON_LINK.split('href="')[1].split('"')[0]

BANNER_CSS: str = """html { scrollbar-gutter: stable; }
header { position: sticky; top: 0; z-index: 5; background: var(--bg);
  border-bottom: 1px solid var(--line); }
.bn { max-width: 1600px; min-height: 56px; margin: 0 auto; padding: 0 20px;
  display: flex; flex-wrap: wrap; align-items: center; gap: 0 10px; }
.bn img { width: 26px; height: 26px; border-radius: 6px; }
.bn h1 { margin: 0 22px 0 0; font-size: 17px; font-weight: 600; }
.bn nav { display: flex; gap: 4px; }
.bn nav a { padding: 16px; line-height: 22px; border-bottom: 2px solid transparent;
  color: var(--dim); font-size: 14px; text-decoration: none; }
.bn nav a:hover, .bn nav a[aria-current] { color: var(--fg); }
.bn nav a[aria-current] { border-color: var(--accent); }
.bn .state { margin: 0 12px 0 auto; color: var(--dim); font-size: 12px; }
.bn .state::before { content: ""; display: inline-block; width: 8px; height: 8px;
  margin-right: 8px; border-radius: 50%; background: var(--dim); }
.bn .state.up::before { background: var(--ok); }
.bn .state.off::before { background: var(--danger); }
.bn button { padding: 5px 12px; }
@media (max-width: 640px) { .bn { padding-bottom: 8px; } .bn .state { display: none; } }
#bannererror { display: none; padding: 10px 20px; border-top: 1px solid var(--danger);
  color: var(--danger); font-size: 13px; text-align: center; }
"""


def banner(page: str) -> str:
    """The banner with the tab of `page` ("/" or "/speed") marked as the open one."""
    tabs = ""
    for path, name in (("/", "Models"), ("/speed", "Speed")):
        mark = ' aria-current="page"' if path == page else ""
        tabs += f'<a href="{path}"{mark}>{name}</a>'
    return f"""<header>
  <div class="bn">
    <img src="{_ICON}" alt="">
    <h1>Vortex</h1>
    <nav>{tabs}</nav>
    <span class="state" id="bannerstate">…</span>
    <button id="restartvortex" title="Restart Vortex">↻ Restart</button>
    <button id="stopvortex" title="Stop Vortex">✕ Stop</button>
  </div>
  <div id="bannererror" role="alert"></div>
</header>
{BANNER_SCRIPT}"""
```

### T4 — src/vortex/ui_model_style.py

`src/vortex/ui_model_style.py` exists and is right. Make only these 1 edits, each a
literal replacement of text that occurs once; change nothing else.

1. Replace
```
#modelhead th, #rows td { padding: 8px; }
```
with
```
#modelhead th, #rows td { padding: 8px 7px; }
```

### T5 — src/vortex/ui.py

`src/vortex/ui.py` exists and is right. Make only these 7 edits; change nothing else.

1. Directly before `from .engine_cells import ENGINE_CELLS_JS` insert
```
from .banner_ui import BANNER_CSS, banner
```
2. In the style part, delete every line from `header {` (the first one, directly after the `body { ... }`
rule) up to and including `header a:hover { color: var(--accent); border-color: var(--accent); }`.
Put this one line in their place, directly before `main { padding: 16px 20px 40px; ...`:
```
/* banner */
```
3. Delete every line from `<header>` up to and including `</header>`. Put this one line in their place,
directly before `<main>`:
```
<!-- banner -->
```
4. Delete the whole `document.getElementById("stopvortex").addEventListener("click", function () { ... });`
statement and the empty line after it, so that
`  document.getElementById("rows").addEventListener("click", function (e) {` comes directly after the
empty line that was before it.
5. Delete the whole `document.getElementById("restartvortex").addEventListener("click", function () { ... });`
statement.
6. Delete the whole `function waitForRestart(btn, tries, wentDown) { ... }` that follows it and the empty
line after it, so that `  // engine updates` comes directly after the empty line that was before edit 5.
7. At the end, in `UI_PAGE`, replace
```
    _PAGE.replace("/* model cells */\n", MODEL_CELLS_CSS + ENGINE_CSS)
```
with
```
    _PAGE.replace("/* banner */\n", BANNER_CSS)
    .replace("<!-- banner -->\n", banner("/"))
    .replace("/* model cells */\n", MODEL_CELLS_CSS + ENGINE_CSS)
```
Self-verify: `stopvortex`, `restartvortex`, `waitForRestart` and `<header>` are nowhere in the file.

### T6 — src/vortex/speed_ui.py

`src/vortex/speed_ui.py` exists and is right. Make only these 4 edits, each a
literal replacement of text that occurs once; change nothing else.

1. Replace
```
"""
```
with
```
"""

from .banner_ui import BANNER_CSS, banner
```

2. Replace
```
header { padding: 14px 20px; border-bottom: 1px solid var(--line);
  display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
header h1 { margin: 0; font-size: 16px; font-weight: 600; letter-spacing: 0.02em; }
header .sub { color: var(--dim); font-size: 12px; }
nav { display: flex; gap: 4px; margin-left: 18px; }
nav a { color: var(--dim); text-decoration: none; padding: 4px 10px; border-radius: 4px; font-size: 13px; }
nav a.on { color: var(--fg); background: var(--panel); border: 1px solid var(--line); }
main { padding: 16px 20px 40px; max-width: 1280px; margin: 0 auto; }
```
with
```
main { padding: 16px 20px 40px; max-width: 1600px; margin: 0 auto; }
```

3. Replace
```
""" + LIVE_CSS + """</style>
```
with
```
""" + BANNER_CSS + LIVE_CSS + """</style>
```

4. Replace
```
<header>
  <h1>vortex</h1>
  <span class="sub">speed</span>
  <nav><a href="/">Models</a><a class="on">Speed</a></nav>
  <span class="sub" style="margin-left:auto">:9000</span>
</header>
<main>
```
with
```
""" + banner("/speed") + """<main>
```
