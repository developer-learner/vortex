# ERD-DELTA v70 — a shorter model list that says when

## Changed acceptance criteria

- AC-96: the columns (ui).
- AC-97: the dot tells the state (ui_model_cells, ui_model_style, ui).
- AC-98: loaded first; dates newest first (ui).
- AC-99: the day a model was added (model_history, app, ui_model_cells).
- AC-100: when a model was last used (model_history, app, ui_model_cells).
- AC-101: the port copies the chat address (ui_model_cells, ui).
- AC-102: "~" marks an estimate (ui).

## Superseded acceptance criteria

- AC-88, its wording for estimates only: "est." after the size becomes "~"
  before it (AC-102). The column, its place and its tooltips stay.
- AC-95, its place only: "dropped" stands beside the name instead of replacing
  "loaded" in the removed Status column (AC-97).

## Changed files

- `src/vortex/model_history.py` — NEW: `ModelHistory`.
- `src/vortex/app.py` — EDIT: record and report the two dates.
- `src/vortex/ui_model_style.py` — NEW: style and icons.
- `src/vortex/ui_model_cells.py` — NEW: cell functions of the page script.
- `src/vortex/ui.py` — EDIT: columns, order, and the new cells.

## Standing invariants these files carry (restated, unchanged)

- In the page script, `m.` reads only fields `/api/catalog` or
  `/api/discovered-models` returns.
- An app built with its own catalog and no `history_path` writes no history file.

## Test-to-file mapping

* `tests/test_ui_model_list.py::test_the_columns_and_their_order`
    -> `src/vortex/ui.py`
* `tests/test_ui_model_list.py::test_a_dot_beside_the_name_tells_the_state`
    -> `src/vortex/ui.py`
* `tests/test_ui_model_list.py::test_progress_shows_where_the_button_was_clicked`
    -> `src/vortex/ui.py`
* `tests/test_ui_model_list.py::test_the_clicked_row_changes_before_the_server_list_does`
    -> `src/vortex/ui.py`
* `tests/test_ui_model_list.py::test_loaded_models_come_first_whatever_the_sort`
    -> `src/vortex/ui.py`
* `tests/test_ui_model_list.py::test_dates_sort_newest_first_and_blanks_stay_last`
    -> `src/vortex/ui.py`
* `tests/test_ui_model_list.py::test_the_endpoint_box_shows_the_port_and_copies_the_address`
    -> `src/vortex/ui.py`
* `tests/test_ui_model_list.py::test_added_shows_a_short_date_with_the_year`
    -> `src/vortex/ui.py`
* `tests/test_ui_model_list.py::test_last_used_counts_back_and_then_shows_the_date`
    -> `src/vortex/ui.py`
* `tests/test_ui_model_list.py::test_an_estimated_context_is_marked_with_a_tilde`
    -> `src/vortex/ui.py`
* `tests/test_model_history.py::test_a_new_model_gets_todays_date_once`
    -> `src/vortex/model_history.py`
* `tests/test_model_history.py::test_it_is_all_there_after_a_restart`
    -> `src/vortex/model_history.py`
* `tests/test_model_history.py::test_a_recorded_approximate_date_is_kept`
    -> `src/vortex/model_history.py`
* `tests/test_model_history.py::test_a_busy_model_is_written_at_most_once_a_minute`
    -> `src/vortex/model_history.py`
* `tests/test_model_history.py::test_an_unreadable_file_is_left_alone`
    -> `src/vortex/model_history.py`
* `tests/test_model_history.py::test_a_failed_write_never_stops_a_model`
    -> `src/vortex/model_history.py`
* `tests/test_model_history.py::test_without_a_file_it_only_remembers`
    -> `src/vortex/model_history.py`
* `tests/test_model_history_api.py::test_loading_counts_as_use_and_survives_a_restart`
    -> `src/vortex/app.py`
* `tests/test_model_history_api.py::test_only_an_answered_message_counts_as_use`
    -> `src/vortex/app.py`
* `tests/test_model_history_api.py::test_a_running_vortex_dates_a_model_it_is_given`
    -> `src/vortex/app.py`
* `tests/test_ui_context.py::test_placeholder_rows_span_the_wider_table`
    -> `src/vortex/ui.py`
* `tests/test_ui_context.py::test_the_cell_marks_estimates_and_unknowns`
    -> `src/vortex/ui.py`
* `tests/test_ui_residency.py::test_a_dropped_model_does_not_read_loaded`
    -> `src/vortex/ui.py`

## Task DAG

Task order: T1 (model_history.py) -> T2 (app.py) -> T3 (ui_model_style.py) -> T4 (ui_model_cells.py) -> T5 (ui.py)

`src/vortex/app.py` depends on `src/vortex/model_history.py`
`src/vortex/ui_model_cells.py` depends on `src/vortex/ui_model_style.py`
`src/vortex/ui.py` depends on `src/vortex/app.py`, `src/vortex/ui_model_style.py` and `src/vortex/ui_model_cells.py`

## Coder briefs (verbatim)

### T1 — src/vortex/model_history.py (when added, when last used)

Create `src/vortex/model_history.py`: a one-line module docstring, a logger, one
constant and one class.

Imports: `from __future__ import annotations`, then `json`, `logging`, `os`,
`threading`, `time`, `from collections.abc import Callable, Iterable`,
`from pathlib import Path`.

`SAVE_EVERY_SECONDS = 60.0` is a module constant, read each time `used` runs.

Class `ModelHistory(path: Path | None = None, clock: Callable[[], float] =
time.time)`. It keeps `self._rows: dict[str, dict[str, object]]`, public id ->
{"added_on", "added_approx", "last_used"}, and a `threading.Lock` held by every
public method.

- `__init__`: when `path` is given and exists, read it as JSON into the rows. When
  reading fails with `OSError` or `ValueError`, or the JSON is not a dict whose
  values are all dicts, log with `logger.exception`, start with no rows and set
  the kept path to None, so the file is left as it is.
- `note(self, public_ids: Iterable[str]) -> None`: every id without a row gets
  {"added_on": today, "added_approx": False, "last_used": None}; today is
  `time.strftime("%Y-%m-%d", time.localtime(self._clock()))`. Save once, and only
  when a row was new. Rows that exist stay as they are.
- `used(self, public_id: str) -> None`: take the row, or a new empty dict for an
  unknown id. With `now = self._clock()`: when the row's "last_used" is a number
  and `0 <= now - last_used < SAVE_EVERY_SECONDS`, return. Otherwise set
  "last_used" to now and save.
- `view(self, public_id: str) -> dict[str, object]`: always exactly the three
  keys: "added_on" (or None), "added_approx" as a bool, "last_used" (or None).
- `_save(self) -> None`: called with the lock held. Without a path do nothing.
  Otherwise make the parent folder (`parents=True, exist_ok=True`), write the
  rows as JSON to `self._path.with_suffix(".tmp")` and `os.replace` it onto the
  path. Log an `OSError` with `logger.exception`; it goes no further.

Self-verify: a second `ModelHistory` on the same path gives the same `view`; the
folder holds only that one file; ruff and mypy are clean.

### T2 — src/vortex/app.py (record and report both dates)

In `src/vortex/app.py`, record when models are added and used, and report it.

1. Imports: `from .catalog import Catalog, load_catalog, save_local_entries`
   becomes `from .catalog import Catalog, CatalogEntry, load_catalog,
   save_local_entries`. Directly before the `from .model_identity import` line add
   `from .model_history import ModelHistory`.
2. `build_app` gets one more parameter at the end: `history_path: Path | None =
   None`. Inside `if catalog is None:`, after `catalog = load_catalog(...)`, add
   `history_path = history_path or _REPO_ROOT / "data/model-history.json"`. After
   that `if` block add `history = ModelHistory(history_path)`.
3. The first line of `_persist` is
   `history.note(e.public_id for e in catalog.entries)`.
4. Directly before `manager = Manager(` add a function
   `_ready(entry: CatalogEntry) -> None` that calls
   `limits.start(entry, lifecycle.occupying_pid)` and then
   `history.used(entry.public_id)`. Pass `on_ready=_ready` in place of the lambda.
5. The first line of `lifespan`, before `residency.start(`, is
   `history.note(e.public_id for e in catalog.entries)`.
6. In the chat route: on the streaming path, call `history.used(entry.public_id)`
   directly before `async def passthrough():`, after the block that returns when
   the upstream status is not 200. On the other path, directly before its
   `return Response(`, call it when `upstream.status_code == 200`.
7. In `catalog_view`, each row gets `**history.view(e.public_id),` directly after
   the "in_memory" line.

Self-verify: a row has "added_on", "added_approx" and "last_used"; a refused
message leaves "last_used" as it was; ruff and mypy are clean.

### T3 — src/vortex/ui_model_style.py (style and icons)

Create `src/vortex/ui_model_style.py`: a one-line module docstring and two
string constants.

1. `MODEL_CELLS_CSS: str`, a raw triple-quoted string that starts directly with
   the first rule, holds exactly these lines and ends with a line break:

main { max-width: 1600px; }
#modelhead th, #rows td { padding: 8px; }
#modelhead th { white-space: nowrap; letter-spacing: 0.03em; }
#rows td { font-size: 13px; }
#rows td.model { min-width: 230px; }
#rows .badge + .badge { margin-left: 4px; }
.name { display: flex; align-items: baseline; }
.name .status-dot { flex: none; margin-right: 10px; }
.status-dot.idle { background: transparent; box-shadow: inset 0 0 0 1px var(--dim); }
.dropped-tag { margin-left: 8px; padding: 0 6px; border: 1px solid var(--warn); border-radius: 4px; color: var(--warn); font-size: 11px; white-space: nowrap; }
button.port { display: inline-flex; align-items: center; justify-content: center; gap: 6px; min-width: 74px; }
button.port svg { width: 12px; height: 12px; flex: none; }
button.port .done, button.port.copied .copy { display: none; }
button.port.copied .done { display: inline; }
button.port.copied { border-color: var(--ok); color: var(--ok); }

2. `COPY_ICONS: str`, these two svg elements joined into one string without a
   line break (two single-quoted Python strings in parentheses):

<svg class="copy" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><rect x="5.5" y="5.5" width="8" height="8" rx="1.5"/><path d="M10.5 3.5v-1h-8v8h1"/></svg>
<svg class="done" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M3 8.5l3.5 3.5L13 4.5"/></svg>

Self-verify: `COPY_ICONS` has no line break and no single quote; ruff is clean.

### T4 — src/vortex/ui_model_cells.py (the cells of the list)

Create `src/vortex/ui_model_cells.py`: a one-line module docstring,
`from .ui_model_style import COPY_ICONS`, and `MODEL_CELLS_JS: str`, page script
built as `"\n  var COPY_ICONS = '" + COPY_ICONS + "';\n" + r"""..."""`. The raw
string holds plain `var`/`function` JavaScript, two spaces deep, one blank line
after each function. `esc(...)` exists in the page. DASH below means
`'<span class="dim">—</span>'`.

- `var MONTHS`: "Jan" to "Dec".
- `shownState(m)`: `m.state === "ready"` gives "dropped" when
  `m.in_memory === false`, else "loaded"; "loading" and "unloading" give
  themselves; all others "idle".
- `nameCell(m, phase)`, with `var state = shownState(m)`, returns
  `<div class="name"><span class="status-dot STATE"PHASE role="img"
  aria-label="STATE" title="STATE"></span><div>NAME TAG<span
  class="model-id">ID</span></div></div>`. The class also has " blink" when
  `phase` is not empty. PHASE is `phase`, inserted as it is. NAME is
  `esc(m.display_name || m.public_id)`, ID is `esc(m.public_id)`. TAG is there when
  `state === "dropped"`: `<span class="dropped-tag" title="The model server freed
  this memory. It reloads on the next message if there is room.">dropped</span>`.
- `endpointCell(m)`: DASH unless `m.state === "ready"` and `m.port`. Else, with
  `url = esc(m.chat_endpoint || ("http://localhost:" + m.port +
  "/v1/chat/completions"))`: `<button type="button" class="port" data-copy="URL"
  title="Copy endpoint: URL" aria-label="Copy endpoint: URL">PORT` + COPY_ICONS +
  `</button>`.
- `dayLabel(year, month, day)`: "16 Aug ’26", with the ’ character and the last
  two digits of the year; month 1 is Jan.
- `usedLabel(seconds, now)`: whole minutes between, never below 0. Under 1 "just
  now"; under 60 "4m ago"; under 1440 "3h ago"; up to 43200 "6d ago"; above that
  `dayLabel` of the local date.
- `usedCell(m)`: DASH when `m.last_used == null`, else `usedLabel(m.last_used,
  Date.now() / 1000)`.
- `addedCell(m)`: DASH without `m.added_on`. Else split it at "-", give `dayLabel`
  numbers, and when `m.added_approx` put `<span class="dim" title="Approximate
  date">~</span>` before it.

Self-verify: the script holds no backslash; ruff is clean.

### T5 — src/vortex/ui.py (use the new cells)

In `src/vortex/ui.py`, the model list loses its Status column and uses the new cells.

1. After the docstring import `MODEL_CELLS_JS` from `.ui_model_cells` and
   `MODEL_CELLS_CSS` from `.ui_model_style`. Rename the constant to `_PAGE`, and
   end the file with:
   `UI_PAGE: str = _PAGE.replace("/* model cells */\n", MODEL_CELLS_CSS).replace("  // model cells\n", MODEL_CELLS_JS)`
2. In `_PAGE` add the line `/* model cells */` directly before `</style>`, and the
   line `  // model cells` directly before `  function renderRows(models) {`.
   Remove the `.state { ... }` rule and the comment above it.
3. Head row: remove the Status `th`. After Endpoint add sortable `th`s
   `data-col="used"` (Last used) and `data-col="added"` (Added). Both
   `colspan="10"` become `colspan="11"`.
4. `sortValue`: replace the "status" line by `"used"` -> `m.last_used` and
   `"added"` -> `m.added_on`.
5. `sortModels`: each list item also gets `top: m.state === "ready" || m.state ===
   "unloading"`. Always sort, also without `col`; first in the comparison:
   `if (a.top !== b.top) return a.top ? -1 : 1;`.
6. In the `modelhead` click, a newly chosen column starts with `dir` -1 for "used"
   and "added", else 1.
7. `contextCell`: an estimate reads `<span class="dim">~</span>` directly before
   the label, without "est.".
8. `renderRows`: remove `dropped`, `dotCls`, `dot`, the `if (dropped)` block and the
   status `<td>`. `stateCell` is "loading…", "unloading…" or "". The model cell is
   `'<td class="model">' + nameCell(m, phase) + "</td>"`. Replace the
   `endpoint`/`portCell` code and its cell by three cells: `endpointCell(m)`,
   `usedCell(m)`, `addedCell(m)`.
9. In the `data-copy` click, `done` adds the class "copied" to `copyBtn` and
   removes it after 1200 ms; its text stays.

Self-verify: `var loaded = m.state === "ready";`, the load, unload and Remove
buttons and the "progress" texts are as before; ruff is clean.
