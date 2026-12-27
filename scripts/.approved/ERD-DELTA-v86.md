# ERD-DELTA v86 — engine updates, place of the tick boxes

## Changed acceptance criteria

- AC-123: the tick boxes are after Latest and appear once a scan has listed the engines (page).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/engine_ui.py` — EDIT: the column after Latest, hidden at first.
- `src/vortex/engine_script.py` — EDIT: the box after Latest; show the column with the list.

## Test-to-file mapping

* `tests/test_engine_ui.py::test_the_panel_has_its_parts`
    -> `src/vortex/engine_ui.py`
* `tests/test_ui_engine_updates.py::test_a_scan_shows_both_versions_and_ticks_nothing`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_the_tick_boxes_wait_for_a_scan`
    -> `src/vortex/engine_script.py`
* `tests/test_ui_engine_updates.py::test_the_panel_is_on_the_page_above_the_wrappers`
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

`src/vortex/engine_ui.py` exists and is right. Make only these 2 edits, each a literal
replacement of lines that occur once; change nothing else.

1. Replace
```
          <th class="tick"><input type="checkbox" id="engineall" aria-label="Select all newer versions" disabled></th>
          <th>Engine</th>
          <th>Current</th>
          <th>Latest</th>
```
with
```
          <th>Engine</th>
          <th>Current</th>
          <th>Latest</th>
          <th id="enginetick" class="tick" hidden><input type="checkbox" id="engineall" aria-label="Select all newer versions" disabled></th>
```

2. Replace
```
<td colspan="5">
```
with
```
<td colspan="4">
```

### T6 — src/vortex/engine_script.py (replaces)

`src/vortex/engine_script.py` exists and is right. Make only these 2 edits, each a literal
replacement of lines that occur once; change nothing else.

1. Replace
```
      html += "<tr><td class=\"tick\">"
        + "<input type=\"checkbox\" data-engine=\"" + esc(e.name) + "\""
        + " aria-label=\"Update " + esc(e.title) + "\""
        + cbChecked + cbDisabled + ">"
        + "</td><td>" + esc(e.title) + "</td>"
        + "<td>" + esc(e.current) + "</td>"
        + "<td" + latestCls + ">" + esc(e.latest) + "</td>"
```
with
```
      html += "<tr><td>" + esc(e.title) + "</td>"
        + "<td>" + esc(e.current) + "</td>"
        + "<td" + latestCls + ">" + esc(e.latest) + "</td>"
        + "<td class=\"tick\"><input type=\"checkbox\" data-engine=\"" + esc(e.name) + "\""
        + " aria-label=\"Update " + esc(e.title) + "\""
        + cbChecked + cbDisabled + "></td>"
```

2. Replace
```
    var ea = document.getElementById("engineall");
```
with
```
    document.getElementById("enginetick").hidden = !engineView.engines.length;
    var ea = document.getElementById("engineall");
```
