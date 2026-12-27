# ERD-DELTA v87 — engine updates, what a scan ticks

## Changed acceptance criteria

- AC-124: the tick boxes and Update selected follow a scan and what is newer (page).

## Superseded acceptance criteria

- AC-117: superseded by AC-124, a scan now ticks what is newer.

## Changed files

- `src/vortex/engine_ui.py` — EDIT: Update selected is hidden at first.
- `src/vortex/engine_script.py` — EDIT: tick what is newer after a scan; show the choice only then.

## Test-to-file mapping

* `tests/test_engine_ui.py::test_the_panel_has_its_parts`
    -> `src/vortex/engine_ui.py`
* `tests/test_ui_engine_updates.py::test_the_panel_is_on_the_page_above_the_wrappers`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_a_scan_shows_both_versions_and_ticks_what_is_newer`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_the_tick_boxes_wait_for_a_scan`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_after_a_page_refresh_the_list_stays_and_choosing_waits_for_a_scan`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_with_nothing_newer_there_is_nothing_to_choose`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_a_new_scan_ticks_again_and_a_failed_one_changes_no_tick`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_a_scan_seen_running_ticks_when_it_ends`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_only_the_ticked_engine_is_sent`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_select_all_ticks_every_newer_version_and_unticks_them`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_ticks_stay_when_the_page_refreshes_itself`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_progress_and_reasons_are_shown`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_stop_waiting_is_sent`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_a_scan_in_progress_and_a_failed_scan_are_told`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_a_refused_update_shows_the_reason`
    -> `src/vortex/engine_script.py`

## Task DAG

Task order: T5 (src/vortex/engine_ui.py) -> T6 (src/vortex/engine_script.py)

## Coder briefs (verbatim)

### T5 — src/vortex/engine_ui.py (replaces)

`src/vortex/engine_ui.py` exists and is right. Make only these 1 edits, each a literal
replacement of text that occurs once; change nothing else.

1. Replace
```
<button id="engineupdate" disabled>
```
with
```
<button id="engineupdate" hidden disabled>
```

### T6 — src/vortex/engine_script.py (replaces)

`src/vortex/engine_script.py` exists and is right. Make only these 6 edits, each a literal
replacement of text that occurs once; change nothing else.

1. Replace
```
  var engineTicks = {};
```
with
```
  var engineTicks = {};
  var engineFresh = false, engineChoosing = false;

  function canChoose() {
    return engineChoosing && engineView.engines.some(function(e) { return e.newer; });
  }
```

2. Replace
```
        + "<td class=\"tick\"><input type
```
with
```
        + (!canChoose() ? "" : "<td class=\"tick\"><input type
```

3. Replace
```
        + cbChecked + cbDisabled + "></td>"
```
with
```
        + cbChecked + cbDisabled + "></td>")
```

4. Replace
```
    document.getElementById("enginetick").hidden = !engineView.engines.length;
```
with
```
    document.getElementById("enginetick").hidden = !canChoose();
    document.getElementById("engineupdate").hidden = !canChoose();
```

5. Replace
```
    engineView = view;
```
with
```
    engineView = view;
    if (view.activity === "scan") engineFresh = true;
    if (engineFresh && view.activity === "") {
      engineFresh = false;
      if (!view.error) {
        engineChoosing = true;
        view.engines.forEach(function(e) { engineTicks[e.name] = e.newer; });
      }
    }
```

6. Replace
```
      .then(showEngineView)
```
with
```
      .then(function(view) {
        if (path === "/scan") engineFresh = true;
        showEngineView(view);
      })
```
