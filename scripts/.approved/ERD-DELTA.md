# ERD-DELTA v88 — engine updates in the Engine wrappers table

## Changed acceptance criteria

- AC-125: updates are part of the Engine wrappers table (page).
- AC-126: Splash is a known wrapper (discovery).

## Superseded acceptance criteria

- AC-123: superseded by AC-125.
- AC-124: superseded by AC-125.

## Changed files

- `src/vortex/engine_cells.py` — NEW: the cells of an engine in the table.
- `src/vortex/engine_ui.py` — EDIT: columns and buttons for the table, no section.
- `src/vortex/engine_script.py` — EDIT: draw through the table.
- `src/vortex/discovery.py` — EDIT: Splash is a known wrapper.
- `src/vortex/ui.py` — EDIT: put the columns, buttons and cells in the table.

## Test-to-file mapping

* `tests/test_engine_cells.py::test_the_cells_say_what_an_engine_does_and_escape_it`
    -> `src/vortex/engine_cells.py`
* `tests/test_engine_ui.py::test_the_columns_and_buttons_are_there_and_wait_for_a_scan`
    -> `src/vortex/engine_ui.py`
* `tests/test_engine_script.py::test_the_script_uses_the_panel_and_keeps_itself_current`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_updates_are_part_of_the_engine_wrappers_table`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_before_a_scan_the_table_is_as_it_was`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_a_scan_shows_both_versions_and_ticks_what_is_newer`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_the_tick_boxes_wait_for_a_scan`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_after_a_page_refresh_only_the_version_is_left_until_a_scan`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_with_nothing_newer_there_is_nothing_to_choose`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_a_new_scan_ticks_again_and_a_failed_one_changes_no_tick`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_a_scan_seen_running_ticks_when_it_ends`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_only_the_ticked_engine_is_sent`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_select_all_ticks_every_newer_version_and_unticks_them`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_ticks_stay_when_the_page_refreshes_itself`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_progress_and_reasons_are_shown`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_stop_waiting_is_sent`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_a_scan_in_progress_and_a_failed_scan_are_told`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_a_refused_update_shows_the_reason`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_when_all_is_updated_the_boxes_go_and_the_result_stays`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_a_page_opened_during_an_update_shows_how_it_goes`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_the_table_is_not_called_empty_while_it_loads`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_an_engine_without_a_row_is_never_updated`
    -> `src/vortex/ui.py`
* `tests/test_discovery.py::test_registry_covers_the_named_wrappers`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_registry_entries_are_sane_and_ordered`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_finds_an_installed_binary_on_path`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_unresolved_wrappers_report_not_installed`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_version_probe_records_first_stdout_line`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_failed_version_probe_reports_empty`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_only_probe_subprocess_is_the_version_check`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_mlx_lm_resolves_only_its_console_script_names`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_shared_default_ports_report_the_port_not_the_process`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_in_catalog_matches_absolute_launch_path_by_basename`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_port_check_reports_open_and_closed`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_in_catalog_reflects_catalog_entries`
    -> `src/vortex/discovery.py`
* `tests/test_discovery.py::test_discovery_module_is_stdlib_only`
    -> `src/vortex/discovery.py`

## Task DAG

Task order: T1 (src/vortex/engine_cells.py) -> T2 (src/vortex/engine_ui.py) -> T3 (src/vortex/engine_script.py) -> T4 (src/vortex/discovery.py) -> T5 (src/vortex/ui.py)

`src/vortex/ui.py` depends on `src/vortex/engine_cells.py`, `src/vortex/engine_ui.py`, `src/vortex/engine_script.py`

## Coder briefs (verbatim)

### T1 — src/vortex/engine_cells.py

Create `src/vortex/engine_cells.py` with exactly this content:
```python
"""What an engine shows in the Engine wrappers table: version, latest, tick box, status."""

__all__ = ["ENGINE_CELLS_JS"]

ENGINE_CELLS_JS: str = r"""  function engineOf(w) {
    var name = w.name === "llama-server" ? "llama.cpp" : w.name;
    return engineView.engines.filter(function(e) { return e.name === name; })[0];
  }

  function listedEngines() {
    return wrapperList.map(engineOf).filter(Boolean);
  }

  function canChoose() {
    return engineChoosing && listedEngines().some(function(e) { return e.newer; });
  }

  function engineStatus(e) {
    if (e.status === "queued") return "next in line";
    if (e.status === "waiting") return "<span class=\"waiting\">waiting: " + esc(e.message) + ". Unload it to go on.</span>";
    if (e.status === "updating") return "updating…";
    if (e.status === "updated") return "<span class=\"updated\">updated</span>";
    if (e.status === "failed") return "<span class=\"failed\">failed: " + esc(e.message) + "</span>";
    return e.newer ? "newer version" : "up to date";
  }

  function engineCells(w) {
    var e = engineOf(w), box = "";
    if (!engineShown) return "<td class=\"words\">" + nm(w.version) + "</td>";
    if (e && canChoose()) {
      box = "<input type=\"checkbox\" data-engine=\"" + esc(e.name) + "\" aria-label=\"Update " + esc(e.title) + "\""
        + (e.newer && engineTicks[e.name] ? " checked" : "")
        + (e.newer && engineView.activity === "" ? "" : " disabled") + ">";
    }
    return "<td class=\"words\">" + (e ? esc(e.current) : nm(w.version)) + "</td>"
      + "<td" + (e && e.newer ? " class=\"newer\"" : "") + ">" + (e ? esc(e.latest) : nm(null)) + "</td>"
      + (canChoose() ? "<td class=\"tick\">" + box + "</td>" : "")
      + "<td class=\"words\">" + (e ? engineStatus(e) : "") + "</td>";
  }
"""
```

### T2 — src/vortex/engine_ui.py (replaces)

Replace the whole content of `src/vortex/engine_ui.py` with exactly this:
```python
"""The engine-update columns and buttons of the Engine wrappers table."""

__all__ = ["ENGINE_BUTTONS", "ENGINE_CSS", "ENGINE_HEAD"]

ENGINE_CSS: str = """\
#enginewrappers .words { white-space: normal; min-width: 16ch; max-width: 30ch; }
#enginewrappers .tick { width: 36px; text-align: center; }
#enginewrappers .newer, #enginewrappers .updated { color: var(--ok); }
#enginewrappers .waiting { color: var(--warn); }
#enginewrappers .failed { color: var(--danger); }
"""

ENGINE_HEAD: str = """\
          <th id="enginelatest" hidden>Latest</th>
          <th id="enginetick" class="tick" hidden><input type="checkbox" id="engineall" aria-label="Select all newer versions" disabled></th>
          <th id="enginestatus" hidden>Status</th>
"""

ENGINE_BUTTONS: str = """\
      <button id="enginescan">Scan for updates</button>
      <button id="engineupdate" hidden disabled>Update</button>
      <button id="enginecancel" hidden>Stop waiting</button>
      <span id="enginenote"></span>
"""
```

### T3 — src/vortex/engine_script.py (replaces)

`src/vortex/engine_script.py` exists and is right. First delete the whole function `canChoose`
and make the body of `renderEngines` this one line:
`if (wrapperList.length) renderWrappers(wrapperList);`
Then: Make only these 8 edits, each a
literal replacement of text that occurs once; change nothing else.

1. Replace
```
  var engineFresh = false, engineChoosing = false;
```
with
```
  var engineFresh = false, engineChoosing = false, engineShown = false;
```

2. Replace
```
    var hasWaiting = false;
    for (var i = 0; i < engineView.engines.length; i++) {
      var e = engineView.engines[i];
```
with
```
    var hasWaiting = false;
    var listed = listedEngines();
    for (var i = 0; i < listed.length; i++) {
      var e = listed[i];
```

3. Replace
```
    var nothingNewer = newerList.length === 0;
```
with
```
    var nothingNewer = newerList.length === 0;
    document.getElementById("enginelatest").hidden = !engineShown;
    document.getElementById("enginestatus").hidden = !engineShown;
```

4. Replace
```
    engineView = view;
```
with
```
    var ended = engineView.activity === "update" && view.activity === "";
    engineView = view;
    if (view.activity === "update") engineShown = true;
```

5. Replace
```
        engineChoosing = true;
```
with
```
        engineChoosing = engineShown = true;
```

6. Replace
```
        delete engineTicks[view.engines[i].name];
      }
    }
    renderEngines();
    updateEngineControls();
```
with
```
        delete engineTicks[view.engines[i].name];
      }
    }
    renderEngines();
    updateEngineControls();
    if (ended) fetch("/api/engine-wrappers/discover", {method: "POST"}).then(pollWrappers).catch(pollWrappers);
```

7. Replace
```
  document.getElementById("enginerows").addEventListener("change", function(e) {
```
with
```
  document.getElementById("wrapperrows").addEventListener("change", function(e) {
```

8. Replace
```
    var names = [];
    for (var i = 0; i < engineView.engines.length; i++) {
      var e = engineView.engines[i];
      if (e.newer && engineTicks[e.name]) names.push(e.name);
    }
    askEngines("/run", {engines: names});
```
with
```
    var chosen = listedEngines().filter(function(e) { return e.newer && engineTicks[e.name]; });
    askEngines("/run", {engines: chosen.map(function(e) { return e.name; })});
```

### T4 — src/vortex/discovery.py (replaces)

`src/vortex/discovery.py` exists and is right. Make only these 1 edits, each a
literal replacement of text that occurs once; change nothing else.

1. Replace
```
        port=8001,
```
with
```
        port=8001,
    ),
    WrapperSpec(
        name="splash",
        kind="cli",
        bin_names=("splash",),
        known_paths=("/opt/homebrew/bin/splash",),
        port=8301,
```

### T5 — src/vortex/ui.py (replaces)

`src/vortex/ui.py` exists and is right. Make only these 7 edits, each a
literal replacement of text that occurs once; change nothing else.

1. Replace
```
from .engine_script import ENGINE_JS
from .engine_ui import ENGINE_CSS, ENGINE_SECTION
```
with
```
from .engine_cells import ENGINE_CELLS_JS
from .engine_script import ENGINE_JS
from .engine_ui import ENGINE_BUTTONS, ENGINE_CSS, ENGINE_HEAD
```

2. Replace
```
  <!-- engine updates -->
```
with
```

```

3. Replace
```
          <th>Version</th>
```
with
```
          <th>Version</th>
          <!-- engine head -->
```

4. Replace
```
      <button data-act="discover">Discover</button>
```
with
```
      <button data-act="discover">Discover</button>
      <!-- engine buttons -->
```

5. Replace
```
  function renderWrappers(wrappers) {
```
with
```
  var wrapperList = [];

  function renderWrappers(wrappers) {
    wrapperList = wrappers || [];
```

6. Replace
```
      html += "<td>" + nm(w.version) + "</td>";
```
with
```
      html += engineCells(w);
```

7. Replace
```
    .replace("  <!-- engine updates -->\n", ENGINE_SECTION)
    .replace("  // engine updates\n", ENGINE_JS)
```
with
```
    .replace("          <!-- engine head -->\n", ENGINE_HEAD)
    .replace("      <!-- engine buttons -->\n", ENGINE_BUTTONS)
    .replace("  // engine updates\n", ENGINE_CELLS_JS + ENGINE_JS)
```
