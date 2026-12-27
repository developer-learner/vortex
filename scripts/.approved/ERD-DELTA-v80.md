# ERD-DELTA v80 — engine updates

## Changed acceptance criteria

- AC-116: scan, with current and latest (versions, updates, page).
- AC-117: tick boxes, select all, only ticked engines are updated (updates, page).
- AC-118: an engine in use waits and says why (updates, routes, page).
- AC-119: nothing starts on an engine being replaced (updates, routes).
- AC-120: truthful result per engine (updates, page).
- AC-121: oMLX is checked, kept and restored; Homebrew keeps old versions (install, versions).
- AC-122: one scan or update at a time (updates, routes, page).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/engine_versions.py` — NEW: installed and newest versions.
- `src/vortex/engine_install.py` — NEW: install one engine.
- `src/vortex/engine_updates.py` — NEW: one scan or update at a time.
- `src/vortex/engine_routes.py` — NEW: routes and the hold on an engine.
- `src/vortex/engine_ui.py` — NEW: the look of the panel.
- `src/vortex/engine_script.py` — NEW: what the panel does.
- `src/vortex/ui.py` — EDIT: put the panel on the page.
- `src/vortex/app.py` — EDIT: connect the routes.

## Standing invariants these files carry (restated, unchanged)

- Vortex never loads or unloads a model by itself for an update.
- Every value from outside is escaped before it is put on the page.

## Test-to-file mapping

* `tests/test_engine_install.py::test_the_new_app_is_in_place_and_the_old_one_is_kept`
    -> `src/vortex/engine_install.py`
* `tests/test_engine_install.py::test_an_older_copy_is_never_overwritten`
    -> `src/vortex/engine_install.py`
* `tests/test_engine_install.py::test_a_changed_download_is_never_opened`
    -> `src/vortex/engine_install.py`
* `tests/test_engine_install.py::test_a_failure_leaves_the_old_app_and_closes_the_image`
    -> `src/vortex/engine_install.py`
* `tests/test_engine_install.py::test_the_old_app_comes_back_when_the_new_one_cannot_be_placed`
    -> `src/vortex/engine_install.py`
* `tests/test_engine_install.py::test_the_other_engines_are_upgraded_by_homebrew_one_at_a_time`
    -> `src/vortex/engine_install.py`
* `tests/test_engine_routes.py::test_scan_then_update_the_ticked_engine`
    -> `src/vortex/app.py`
* `tests/test_engine_routes.py::test_a_wrong_choice_is_refused_with_a_reason`
    -> `src/vortex/app.py`
* `tests/test_engine_routes.py::test_nothing_starts_on_an_engine_while_it_is_replaced`
    -> `src/vortex/app.py`
* `tests/test_engine_routes.py::test_waiting_can_be_given_up_from_the_page`
    -> `src/vortex/app.py`
* `tests/test_engine_routes.py::test_loaded_and_starting_models_use_their_engine`
    -> `src/vortex/engine_routes.py`
* `tests/test_engine_routes.py::test_a_program_outside_vortex_also_uses_an_engine`
    -> `src/vortex/engine_routes.py`
* `tests/test_engine_routes.py::test_a_running_program_is_found_by_its_folder`
    -> `src/vortex/engine_routes.py`
* `tests/test_engine_script.py::test_the_script_uses_the_panel_and_keeps_itself_current`
    -> `src/vortex/engine_script.py`
* `tests/test_engine_ui.py::test_the_panel_has_its_parts`
    -> `src/vortex/engine_ui.py`
* `tests/test_engine_updates.py::test_nothing_is_shown_before_the_first_scan`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_a_scan_lists_current_and_latest`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_a_failed_scan_says_why_and_keeps_the_last_list`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_only_the_chosen_engine_is_updated`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_an_engine_in_use_waits_while_the_others_go_on`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_waiting_can_be_given_up`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_giving_up_does_not_break_off_an_update`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_a_failure_is_told_and_the_next_engine_goes_on`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_an_update_that_changed_nothing_is_a_failure`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_the_engine_being_replaced_is_held`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_the_engine_is_held_before_looking_who_uses_it`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_one_thing_at_a_time`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_updates.py::test_only_engines_with_a_newer_version_can_be_updated`
    -> `src/vortex/engine_updates.py`
* `tests/test_engine_versions.py::test_the_five_engines_and_their_versions`
    -> `src/vortex/engine_versions.py`
* `tests/test_engine_versions.py::test_each_engine_knows_its_title_runtime_and_folder`
    -> `src/vortex/engine_versions.py`
* `tests/test_engine_versions.py::test_versions_are_compared_as_numbers`
    -> `src/vortex/engine_versions.py`
* `tests/test_engine_versions.py::test_an_engine_that_is_not_installed_is_left_out`
    -> `src/vortex/engine_versions.py`
* `tests/test_engine_versions.py::test_homebrew_is_refreshed_first_only_when_asked`
    -> `src/vortex/engine_versions.py`
* `tests/test_engine_versions.py::test_an_unreadable_answer_is_an_engine_error`
    -> `src/vortex/engine_versions.py`
* `tests/test_engine_versions.py::test_a_command_returns_its_output_and_keeps_old_versions`
    -> `src/vortex/engine_versions.py`
* `tests/test_engine_versions.py::test_a_failing_command_says_its_last_line`
    -> `src/vortex/engine_versions.py`
* `tests/test_ui_engine_updates.py::test_the_panel_is_on_the_page_above_the_wrappers`
    -> `src/vortex/ui.py`
* `tests/test_ui_engine_updates.py::test_a_scan_shows_both_versions_and_ticks_nothing`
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

## Task DAG

Task order: T1 (engine_versions.py) -> T2 (engine_install.py) -> T3 (engine_updates.py) -> T4 (engine_routes.py) -> T5 (engine_ui.py) -> T6 (engine_script.py) -> T7 (ui.py) -> T8 (app.py)

`src/vortex/engine_install.py` depends on `src/vortex/engine_versions.py`
`src/vortex/engine_updates.py` depends on `src/vortex/engine_versions.py`, `src/vortex/engine_install.py`
`src/vortex/engine_routes.py` depends on `src/vortex/engine_versions.py`, `src/vortex/engine_updates.py`
`src/vortex/ui.py` depends on `src/vortex/engine_ui.py`, `src/vortex/engine_script.py`
`src/vortex/app.py` depends on `src/vortex/engine_routes.py`, `src/vortex/engine_updates.py`

## Coder briefs (verbatim)

### T1 — src/vortex/engine_versions.py (installed and newest versions)

Create `src/vortex/engine_versions.py`: module docstring, `__all__` with every name below, no pydantic.
1. `BREW = "/opt/homebrew/bin/brew"`; `OMLX_APP = Path("/Applications/oMLX.app")`.
2. `class EngineError(RuntimeError)`: a failed scan or update, in words for the page.
3. Frozen dataclass `Engine(name, title, runtime, package, folder)`, all str. Frozen dataclass `EngineVersion(name: str, current: str, latest: str, newer: bool, url: str = "", sha256: str = "")`.
4. `ENGINES: tuple[Engine, ...]`, in this order:
   - "omlx", "oMLX", "omlx", "omlx", "/Applications/oMLX.app/"
   - "splash", "Splash", "splash", "incoai/tap/splash", "/opt/homebrew/Cellar/splash/"
   - "mlx-serve", "mlx-serve", "mlx-serve", "ddalcu/mlx-serve/mlx-serve", "/opt/homebrew/Cellar/mlx-serve/"
   - "mtplx", "MTPLX", "mtplx", "youssofal/mtplx/mtplx", "/opt/homebrew/Cellar/mtplx/"
   - "llama.cpp", "llama.cpp", "llama-server", "llama.cpp", "/opt/homebrew/Cellar/llama.cpp/"
5. `run_command(argv: list[str], timeout: float = 1800.0) -> str`: `subprocess.run` with captured text, `check=False`, stdin DEVNULL and env = `os.environ` plus HOMEBREW_NO_AUTO_UPDATE, HOMEBREW_NO_INSTALL_CLEANUP, HOMEBREW_NO_ASK and NONINTERACTIVE, all "1". Return stdout. EngineError, `raise ... from exc`: TimeoutExpired "<program> took too long"; OSError "<program> could not be started: <exc>". On a non-zero exit EngineError with exactly the last non-blank line of stderr, stripped (stdout when stderr is empty; "<program> failed" when both are).
6. `read_versions(run=run_command, app: Path = OMLX_APP, refresh: bool = True) -> list[EngineVersion]`. When refresh: `run([BREW, "update", "--quiet"])`. Then `run([BREW, "info", "--json=v2", "--formula", *packages])` for the four engines that are not oMLX, then `run([BREW, "info", "--json=v2", "--cask", "omlx"])`.
   - A formula in `["formulae"]`: current = "linked_keg", else the last of "installed" by its "version", else leave it out; latest = `["versions"]["stable"]`, plus "_" and "revision" when that is not 0.
   - oMLX: current = CFBundleShortVersionString in `app / "Contents/Info.plist"` (plistlib), left out when unreadable; latest, url and sha256 = "version", "url", "sha256" of `["casks"][0]`.
   - newer: the tuple of all integers in latest is greater than that in current.
   - ValueError, KeyError, IndexError or TypeError while reading: EngineError "Homebrew's answer could not be read".
   - Return in ENGINES order.

### T2 — src/vortex/engine_install.py (install one engine)

Create `src/vortex/engine_install.py` with a module docstring and `__all__ = ["install_engine", "install_omlx"]`. From `.engine_versions` import BREW, ENGINES, OMLX_APP, EngineError, EngineVersion, run_command.
1. `download(url: str, target: Path) -> None`: `httpx.stream("GET", url, follow_redirects=True, timeout=60.0)`, `raise_for_status()`, write `iter_bytes()` to target. httpx.HTTPError becomes EngineError "the download failed: <exc>".
2. `install_omlx(version: EngineVersion, run=run_command, fetch=download, app: Path = OMLX_APP, old_apps: Path = Path.home() / ".omlx/app-backup") -> None`. `staged = app.with_name(".oMLX-new.app")`. In this order:
   a. In a `tempfile.TemporaryDirectory()`: `fetch(version.url, image)`. When its SHA-256 (`hashlib.file_digest`) is not `version.sha256`: EngineError "the download is damaged or was changed; nothing was installed", before any `run`.
   b. `run(["/bin/rm", "-rf", str(staged)])`; `run(["/usr/bin/hdiutil", "attach", "-nobrowse", "-readonly", "-mountpoint", str(mount), str(image)])`, with mount a path inside the temporary folder.
   c. In a `try`: `run(["/usr/bin/ditto", str(mount / "oMLX.app"), str(staged)])`; in its `finally`: `run(["/usr/bin/hdiutil", "detach", "-force", str(mount)])`.
   d. Read CFBundleShortVersionString from `staged / "Contents/Info.plist"` with plistlib. Unreadable: EngineError "the download holds no oMLX app; nothing was installed". Not `version.latest`: EngineError f"the download holds {arrived}, not {version.latest}; nothing was installed".
   e. Create old_apps with parents. The kept name is `old_apps / f"oMLX-{version.current}.app"`; while it exists use "-2", "-3" and so on before ".app". Rename app to the kept name, then staged to app. When the second rename raises OSError, rename the kept app back to app and raise again. Any OSError in this step becomes EngineError f"oMLX could not be replaced: {exc}".
3. `install_engine(version: EngineVersion, run=run_command) -> None`: name "omlx" calls `install_omlx(version, run)`; any other calls only `run([BREW, "upgrade", "--formula", package])`, with package from the engine of that name in ENGINES.
Type `run` as `Callable[[list[str]], str]` and `fetch` as `Callable[[str, Path], None]`. Chain every error with `from exc`. Self-verify: ruff and mypy are clean.

### T3 — src/vortex/engine_updates.py (one scan or update at a time)

Create `src/vortex/engine_updates.py`: docstring, `__all__ = ["EngineBusy", "EngineUpdates"]`, `class EngineBusy(RuntimeError)`.
`EngineUpdates(in_use, versions=read_versions, install=install_engine, wait_seconds: float = 5.0)`; type the first three as Callables: in_use from Engine to list[str], versions to list[EngineVersion], install from EngineVersion to None. One `threading.Lock` guards all state and is never held while calling in_use, versions or install. State: activity "", "scan" or "update"; error; scanned; found versions by name; status and message by name; held engine name; a `threading.Event` for giving up.
- `view() -> dict`: keys "activity", "scanned", "error", "engines"; "engines" lists found engines in ENGINES order with keys name, title, current, latest, newer, status, message. Status is "", "queued", "waiting", "updating", "updated" or "failed".
- `installing() -> Engine | None`: the held engine.
- `scan()`: begin "scan", then a daemon thread calls `versions(refresh=True)`, stores the versions and sets scanned. On an exception keep the old list and set error to `str(exc)`. At the end activity is "".
- `start(names: list[str])`: ValueError starting with "no newer version" when names is empty or one is not found or not newer; check this before beginning. Begin "update" with each name "queued", then a daemon thread works.
- Beginning, under one lock: EngineBusy "a scan is running" or "an update is running" when activity is not ""; else set activity, clear error, all statuses and the event.
- `cancel()`: set the event.
The update thread goes through the names in rounds until none is left. For each name, unless the event is set: hold the engine FIRST, then ask `in_use(engine)`.
  a. Someone uses it: status "waiting", message "in use by " + names joined with ", "; it stays for the next round.
  b. Free: status "updating", `install(version)`, then `versions(refresh=False)`. Not in that list: failed, "it can no longer be found"; still newer: failed, f"still at {current}"; else store the version, status "updated", message "".
  c. Any exception: status "failed" with `str(exc)`; go on with the next name.
  Always release the hold after each name (`finally`).
Between rounds call `event.wait(wait_seconds)`. When the event is set, names still left get status "" and message "". At the end activity is "" (`finally`).
Catch `Exception` only together with `logger.exception(...)`. Self-verify: ruff and mypy are clean.

### T4 — src/vortex/engine_routes.py (routes and the hold on an engine)

Create `src/vortex/engine_routes.py`: docstring, `__all__ = ["engine_users", "register_engine_routes"]`. `import psutil  # type: ignore[import-untyped]`. `Manager` is in `src/vortex/manager.py`.
1. `_other_programs(folder: str) -> bool`: for each `psutil.process_iter(["exe", "cmdline"])`, take `process.info["exe"]` and the first three of `process.info["cmdline"]` (either may be None); True when one of these texts starts with folder.
2. `engine_users(manager: Manager, others: Callable[[str], bool] = _other_programs)` returns a function (type it as a Callable) from an `Engine` to list[str]. Held ids: public_id of every `manager.occupied_entries()`, plus `manager.ops.active().public_id` when that is not None. Result: `display_name or public_id` of the entries in `manager.catalog.entries` (in that order) whose runtime is `engine.runtime` and whose id is held. When there are none: `["another program"]` if `others(engine.folder)`, else `[]`.
3. `register_engine_routes(app: FastAPI, manager: Manager, updates: EngineUpdates) -> None`:
   - An `@app.middleware("http")`, written like the one in `src/vortex/speed_routes.py`: for a POST while `updates.installing()` is an engine, answer `JSONResponse(status_code=409, content={"detail": {"message": f"{engine.title} is being updated", "busy": True}})` when the path is "/api/restart" or "/api/shutdown", or matches `/api/models/([^/]+)/load` in full and `manager.catalog.by_public_id(id)` has runtime `engine.runtime`. Everything else goes to `call_next`.
   - `GET /api/engine-updates` returns `updates.view()`.
   - `POST /api/engine-updates/scan`, status 202: `updates.scan()`, then the view.
   - `POST /api/engine-updates/run`, status 202, `body: dict`: `body.get("engines")` must be a list of str, else HTTPException 400 with detail `{"message": "engines must be a list of names"}`. `updates.start(names)`, then the view. ValueError: 400 with detail `{"message": str(exc)}`.
   - `POST /api/engine-updates/cancel`: `updates.cancel()`, then the view.
   - EngineBusy in scan and run: 409 with detail `{"message": str(exc), "busy": True}`.
Route functions are plain `def`. Chain errors with `from exc`. Self-verify: ruff and mypy are clean.

### T5 — src/vortex/engine_ui.py (the look of the panel)

Create `src/vortex/engine_ui.py`: docstring, `__all__ = ["ENGINE_CSS", "ENGINE_SECTION"]` and two str constants with exactly this text, each ending in a newline. Engine in the markup is a column title, not the class in `src/vortex/engine_versions.py`.
`ENGINE_CSS`:
```css
#engineupdates .bar { display: flex; align-items: center; gap: 10px; margin-top: 10px; }
#engineupdates .tick { width: 36px; text-align: center; }
#engineupdates .newer, #engineupdates .updated { color: var(--ok); }
#engineupdates .waiting { color: var(--warn); }
#engineupdates .failed { color: var(--danger); }
```
`ENGINE_SECTION`, keeping the two leading spaces of its first line:
```html
  <section id="engineupdates">
    <h2>Engine updates</h2>
    <table>
      <thead>
        <tr>
          <th class="tick"><input type="checkbox" id="engineall" aria-label="Select all newer versions" disabled></th>
          <th>Engine</th>
          <th>Current</th>
          <th>Latest</th>
          <th>Status</th>
        </tr>
      </thead>
      <tbody id="enginerows">
        <tr class="empty"><td colspan="5">press Scan to look for newer versions</td></tr>
      </tbody>
    </table>
    <div class="bar">
      <button id="enginescan">Scan</button>
      <button id="engineupdate" disabled>Update selected</button>
      <button id="enginecancel" hidden>Stop waiting</button>
      <span id="enginenote"></span>
    </div>
  </section>
```

### T6 — src/vortex/engine_script.py (what the panel does)

Create `src/vortex/engine_script.py`: docstring, `__all__ = ["ENGINE_JS"]`, and `ENGINE_JS: str`, a raw string of plain ES5 JavaScript indented by two spaces and ending in a blank line. It runs inside the page's script, which has `esc(text)`, `setError(text)` and `POLL_MS`; use only `document.getElementById`. The ids are in ENGINE_SECTION.
Keep the last view, `{activity: "", scanned: false, error: "", engines: []}`, and the ticks by engine name.
- `renderEngines()`: one `<tr>` per engine with five `<td>`: a checkbox with `data-engine="<name>"` and an aria-label, written " checked" when newer and ticked, and " disabled" unless newer and activity is ""; title; current; latest, class "newer" when newer; status. Escape every value. Leave the rows alone when there are no engines.
- Status text: queued "next in line"; waiting "waiting: " + message + ". Unload it to go on."; updating "updating…"; updated "updated"; failed "failed: " + message, each of waiting, updated, failed in a span with its own class; no status: "newer version" or "up to date". Write `esc(e.message)`.
- `engineall`: disabled when busy or nothing is newer; checked when every newer engine is ticked. `enginescan`: disabled when busy. `engineupdate`: disabled when busy or nothing newer is ticked. `enginecancel`: hidden unless an engine is waiting. `enginenote` textContent: "scanning…" while activity is "scan", else "Scan failed: " + error when there is an error, else "".
- Showing a view: ignore a reply without `engines`; drop the tick of an engine with status "updated"; render.
- `askEngines(path, body)`: fetch "/api/engine-updates" + path; with a path it is a POST with a JSON header and `JSON.stringify(body || {})`. When not ok, throw an Error with `detail.message` or the status; else show the view. Catch: `setError("Engine updates: " + e.message)`.
- "change" on `enginerows`: `e.target.getAttribute("data-engine")` and `e.target.checked`; on `engineall`: set all newer ones to `e.target.checked`. Then render.
- "click": `enginescan` "/scan"; `enginecancel` "/cancel"; `engineupdate` "/run" with `{engines: <ticked newer names, in order>}`.
- `function pollEngines()` asks with path "". End with `pollEngines();` and `setInterval(pollEngines, POLL_MS);`.

### T7 — src/vortex/ui.py (put the panel on the page)

Edit `src/vortex/ui.py` in four places; change nothing else.
1. Directly before `from .tab_icon import ICON_LINK` add `from .engine_script import ENGINE_JS` and `from .engine_ui import ENGINE_CSS, ENGINE_SECTION`.
2. Directly before the line `  <section id="enginewrappers">` add the line `  <!-- engine updates -->`.
3. Near the end of the script, directly before the line `  pollStatus();` that is followed by `  pollCatalog();` and `  pollWrappers();`, add the line `  // engine updates`.
4. Replace the last statement, `UI_PAGE: str = ...`, with
```python
UI_PAGE: str = (
    _PAGE.replace("/* model cells */\n", MODEL_CELLS_CSS + ENGINE_CSS)
    .replace("  // model cells\n", MODEL_CELLS_JS)
    .replace("  <!-- engine updates -->\n", ENGINE_SECTION)
    .replace("  // engine updates\n", ENGINE_JS)
)
```
Self-verify: each of the three engine texts is in `UI_PAGE` once.

### T8 — src/vortex/app.py (connect the routes)

Edit `src/vortex/app.py` in three places; change nothing else.
1. Directly before `from .labels import publisher_for` add `from .engine_routes import engine_users, register_engine_routes` and `from .engine_updates import EngineUpdates`.
2. In `build_app`, after the parameter `history_path: Path | None = None,` add `engine_updates: EngineUpdates | None = None,`.
3. At the end of `build_app`, after the `register_speed_routes(...)` call and before `return app`, add `register_engine_routes(app, manager, engine_updates or EngineUpdates(engine_users(manager)))`.
Self-verify: ruff and mypy are clean.
