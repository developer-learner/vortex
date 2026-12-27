# ERD-DELTA v89 — engine updates, old lines left in engine_script.py

## Changed acceptance criteria

- AC-125: the page script asks only for parts that are on the page (page).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/engine_script.py` — EDIT: delete the old drawing of the removed section.

## Test-to-file mapping

* `tests/test_engine_script.py::test_the_script_asks_only_for_parts_that_are_on_the_page`
    -> `src/vortex/engine_script.py`
* `tests/test_engine_script.py::test_the_script_uses_the_panel_and_keeps_itself_current`
    -> `src/vortex/engine_script.py`

## Task DAG

Task order: T1 (src/vortex/engine_script.py)

## Coder briefs (verbatim)

### T1 — src/vortex/engine_script.py (replaces)

`src/vortex/engine_script.py` is right except for old lines left in `renderEngines`. Delete exactly this block, which
occurs once, and change nothing else:
```
    var tbody = document.getElementById("enginerows");
    var html = "";
    for (var i = 0; i < engineView.engines.length; i++) {
      var e = engineView.engines[i];
      var ticked = !!engineTicks[e.name];
      var status = "";
      if (e.status === "waiting") {
        status = "<span class=\"waiting\">waiting: " + esc(e.message) + ". Unload it to go on.</span>";
      } else if (e.status === "updating") {
        status = "updating…";
      } else if (e.status === "updated") {
        status = "<span class=\"updated\">updated</span>";
      } else if (e.status === "failed") {
        status = "<span class=\"failed\">failed: " + esc(e.message) + "</span>";
      } else if (e.newer) {
        status = "newer version";
      } else {
        status = "up to date";
      }
      if (e.status === "queued") status = "next in line";
      var latestCls = e.newer ? " class=\"newer\"" : "";
      var cbChecked = (e.newer && ticked) ? " checked" : "";
      var cbDisabled = (e.newer && engineView.activity === "") ? "" : " disabled";
      html += "<tr><td>" + esc(e.title) + "</td>"
        + "<td>" + esc(e.current) + "</td>"
        + "<td" + latestCls + ">" + esc(e.latest) + "</td>"
        + (!canChoose() ? "" : "<td class=\"tick\"><input type=\"checkbox\" data-engine=\"" + esc(e.name) + "\""
        + " aria-label=\"Update " + esc(e.title) + "\""
        + cbChecked + cbDisabled + "></td>")
        + "<td>" + status + "</td></tr>";
    }
    tbody.innerHTML = html;
```
Self-verify: the body of `renderEngines` is only `if (wrapperList.length) renderWrappers(wrapperList);`,
and `enginerows` is nowhere in the file.
