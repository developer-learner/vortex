# ERD-DELTA v94 — a thinking switch per model

## Changed acceptance criteria

- AC-134: a Thinking switch for each model, followed by every request.
- AC-135: a request that says something about thinking itself wins.
- AC-136: the switches are kept, shown and changed through the API.
- AC-137: the switch in the model list.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/thinking.py` — NEW: what the user chose per model, and what that adds to a request.
- `src/vortex/thinking_routes.py` — NEW: the route that changes a switch.
- `src/vortex/app.py` — EDIT: follow the switch in every request, show it in the catalog.
- `src/vortex/ui_thinking.py` — NEW: the look and the script of the switch.
- `src/vortex/ui_model_style.py` — EDIT: the name column leaves room.
- `src/vortex/ui.py` — EDIT: the new column.

## Test-to-file mapping

* `tests/test_thinking.py::test_off_asks_the_model_not_to_think`
    -> `src/vortex/thinking.py`
* `tests/test_thinking.py::test_the_other_template_settings_stay`
    -> `src/vortex/thinking.py`
* `tests/test_thinking.py::test_on_asks_the_model_to_think`
    -> `src/vortex/thinking.py`
* `tests/test_thinking.py::test_the_request_that_says_something_itself_wins`
    -> `src/vortex/thinking.py`
* `tests/test_thinking.py::test_an_empty_field_says_nothing`
    -> `src/vortex/thinking.py`
* `tests/test_thinking.py::test_empty_template_settings_say_nothing`
    -> `src/vortex/thinking.py`
* `tests/test_thinking.py::test_engines_that_do_not_think_unasked_start_off`
    -> `src/vortex/thinking.py`
* `tests/test_thinking.py::test_a_choice_survives_a_restart`
    -> `src/vortex/thinking.py`
* `tests/test_thinking.py::test_without_a_file_the_choice_still_works`
    -> `src/vortex/thinking.py`
* `tests/test_thinking.py::test_a_file_that_cannot_be_read_is_left_alone`
    -> `src/vortex/thinking.py`
* `tests/test_thinking.py::test_the_file_holds_only_what_was_chosen`
    -> `src/vortex/thinking.py`
* `tests/test_thinking_routes.py::test_the_switch_goes_off_and_on`
    -> `src/vortex/thinking_routes.py`
* `tests/test_thinking_routes.py::test_an_unknown_model_is_refused`
    -> `src/vortex/thinking_routes.py`
* `tests/test_thinking_routes.py::test_only_true_or_false_is_taken`
    -> `src/vortex/thinking_routes.py`
* `tests/test_thinking_api.py::test_off_reaches_the_model_on_the_next_request`
    -> `src/vortex/app.py`
* `tests/test_thinking_api.py::test_the_apps_own_choice_reaches_the_model_unchanged`
    -> `src/vortex/app.py`
* `tests/test_thinking_api.py::test_automatic_choice_uses_each_models_own_switch`
    -> `src/vortex/app.py`
* `tests/test_thinking_api.py::test_the_list_shows_the_switch_and_a_restart_keeps_it`
    -> `src/vortex/app.py`
* `tests/test_live_speed_api.py::test_a_finished_answer_counts_and_arrives_unchanged`
    -> `src/vortex/app.py`
* `tests/test_ui_thinking.py::test_the_switch_has_its_own_look_for_every_state`
    -> `src/vortex/ui_thinking.py`
* `tests/test_ui_thinking.py::test_the_script_has_the_cell_and_the_switch`
    -> `src/vortex/ui_thinking.py`
* `tests/test_models_table_fits.py::test_the_name_leaves_room_for_the_thinking_switch`
    -> `src/vortex/ui_model_style.py`
* `tests/test_ui_thinking.py::test_the_page_has_the_switch_in_its_list`
    -> `src/vortex/ui.py`
* `tests/test_ui_thinking.py::test_each_row_shows_its_own_switch_loaded_or_not`
    -> `src/vortex/ui.py`
* `tests/test_ui_thinking.py::test_a_press_shows_at_once_and_is_sent`
    -> `src/vortex/ui.py`
* `tests/test_ui_thinking.py::test_a_switch_that_fails_goes_back_and_says_so`
    -> `src/vortex/ui.py`
* `tests/test_ui_context.py::test_placeholder_rows_span_the_wider_table`
    -> `src/vortex/ui.py`
* `tests/test_ui_model_list.py::test_the_columns_and_their_order`
    -> `src/vortex/ui.py`

## Task DAG

Task order: T1 (src/vortex/thinking.py) -> T2 (src/vortex/thinking_routes.py) -> T3 (src/vortex/app.py) -> T4 (src/vortex/ui_thinking.py) -> T5 (src/vortex/ui_model_style.py) -> T6 (src/vortex/ui.py)

`src/vortex/thinking_routes.py` depends on `src/vortex/thinking.py`
`src/vortex/app.py` depends on `src/vortex/thinking.py`, `src/vortex/thinking_routes.py`
`src/vortex/ui.py` depends on `src/vortex/ui_thinking.py`, `src/vortex/ui_model_style.py`

## Coder briefs (verbatim)

### T1 — src/vortex/thinking.py

Create `src/vortex/thinking.py`. Standard library only. Type every function; mypy checks this file. Two public names.

`with_thinking(body: dict[str, object], on: bool) -> dict[str, object]` returns the request to send on. It never changes `body` or anything inside it.
- The request already says something about thinking: return the same content, with nothing added. It says something when one of these fields is present and not None, at any value, also False or 0: `enable_thinking`, `reasoning_effort`, `reasoning`, `thinking`, `thinking_budget`, `thinking_token_budget`. The same names count inside `chat_template_kwargs`.
- `chat_template_kwargs` that is neither an object nor None: return the same content, with nothing added.
- Otherwise return a copy in which `chat_template_kwargs` also holds `enable_thinking`, set to `on`. Its other keys stay. If the field is missing or None, it becomes an object with only that key. When `on` is false, the copy also gets `thinking_budget` 0, at the top level, not inside.

`class ThinkingStore` remembers what the user chose per model.
- `__init__(self, path: Path | None)`: nothing is chosen at first. The file is a JSON object from model id to true or false. In this order:
  1. `path` is None, or `path.exists()` is false: return. That is normal, not a fault: a later `switch` creates the file.
  2. In one `try`, read it. If it is not an object, or a value is not a `bool`, raise `TypeError`. Then keep it.
  3. One `except (OSError, ValueError, TypeError)`: log with `logger.exception`, keep nothing chosen, and set the kept path to None, so that this file is never written.
- `is_on(self, public_id: str, engine: str) -> bool`: what the user chose; if nothing, False for the engines `mlx-serve` and `mlx-dspark`, which do not think unless asked, and True for any other.
- `switch(self, public_id: str, on: bool) -> None`: keep the choice, then save, unless the kept path is None. Hold a `threading.Lock` for both. Save with sorted keys, make the folder if needed, write to a temporary file beside it and move that into place with `os.replace`, as `src/vortex/model_history.py` does. Log an `OSError` with `logger.exception`; do not raise it. Do not clean up the temporary file. Lint refuses `except` with only `pass`, a caught exception with an unused name, and `ValueError` for a wrong type.

### T2 — src/vortex/thinking_routes.py

Create `src/vortex/thinking_routes.py`, in the manner of `src/vortex/live_routes.py`.

`register_thinking_routes(app: FastAPI, catalog: Catalog, thinking: ThinkingStore) -> None` adds one route to `app`: `POST /api/models/{public_id}/thinking`.
- The request body is a pydantic model at module level with one required field `on` of type `StrictBool`, so that anything but true or false gets 422.
- If `catalog.by_public_id(public_id)` finds nothing: `HTTPException` 404 with detail "unknown", and nothing is switched.
- Otherwise call `thinking.switch` and answer with `public_id` and `thinking`, the state now: `thinking.is_on` of the `public_id` and the found entry's `engine`.

`Catalog` comes from `.catalog`, `ThinkingStore` from `.thinking`. The route function returns `dict`.

### T3 — src/vortex/app.py

`src/vortex/app.py` exists and is right. Make only these edits; change nothing else.

1. Import `ThinkingStore` and `with_thinking` from `.thinking`, and `register_thinking_routes` from `.thinking_routes`, after the import from `.speed_routes`.
2. `build_app` gets one more argument at the end, after `live_speed_path`: `thinking_path`, of type `Path | None`, None by default.
3. Where `live_speed_path` gets its standard value because no catalog was given, `thinking_path` gets one in the same way: `data/thinking.json` under `_REPO_ROOT`.
4. After the line that makes `live`, make `thinking`, a `ThinkingStore` on `thinking_path`.
5. A request is sent on in two places, each a line that begins with `forwarded = {**`: one inside `_try_candidate` (from `request_body`) and one for a named model (from `body`). In both, spread the result of `with_thinking` instead of the request itself, with `thinking.is_on` of that `entry`'s `public_id` and `engine`. `"model"` stays the last key, as now.
6. In `catalog_view`, each row gets the key `"thinking"` with `thinking.is_on` of that model's `public_id` and `engine`, directly after the line that spreads `history.view`.
7. Directly before the line `@app.get("/api/catalog")`, call `register_thinking_routes` with `app`, `catalog` and `thinking`.

### T4 — src/vortex/ui_thinking.py

Create `src/vortex/ui_thinking.py` with two string constants, `THINKING_CSS` and `THINKING_JS` (raw). No imports. A blank first line is fine. Both end with a line break: no `strip`.

`THINKING_CSS` styles a switch: a button with class `tk` that holds an empty `<i>` (the track; `i::after` is the knob) and a `<span>` with the word. Colours only as `var(--name)`: ok, line, dim, fg, accent. Exactly these selectors, one space before each `{`:
- `.tk` : inline-flex, centred, gap 6px, padding 3px 0, no border or background, 12px text in `--dim`.
- `.tk i` : 28px by 16px, radius 8px, position relative, does not shrink, background `--line`, 1px inset line in `--dim`.
- `.tk i::after` : empty content, absolute, left and top 3px, 10px round, background `--dim`, 0.15s transition on `left`.
- `.tk span` : min-width 20px, left-aligned.
- `.tk[aria-checked=true]` : text in `--fg`. Its `i`: background `--ok`, no inset line. Its `i::after`: left 15px, background `--fg`.
- `.tk:hover:not(:disabled)` : text in `--accent`. Its `i`: a 1px outline in `--accent`, 1px away.
- `.tk:focus-visible` : a 2px outline in `--accent`, 3px away, radius 4px.
- `.tk:disabled` : opacity 0.4, cursor not-allowed.

`THINKING_JS` goes among the functions of the page's script and uses its `esc`, `renderRows`, `setError` and `lastModels` (the rows shown). No arrow functions. Indent by two spaces: each function starts a line with `  function `. It holds:
- a variable: an object from model id to the state asked for, not yet answered.
- `function thinkingCell(m)`: returns the HTML of one switch. While `m.public_id` awaits an answer, it shows the state asked for and is `disabled`. Otherwise it is on unless `m.thinking` is false. The button has `type="button"`, `class="tk"`, `role="switch"`, `data-act="thinking"`, `data-id` with the id, `aria-checked` "true" or "false", and `aria-label` "Thinking for " and the id. Pass the id through `esc` both times. Inside: the empty `<i></i>` and a `<span>` with `On` or `Off`.
- `function setThinking(id, on)`: note the state and call `renderRows(lastModels)`. Then POST the JSON `{on: on}` to `/api/models/` + `encodeURIComponent(id)` + `/thinking` with a JSON content type. If ok, copy `thinking` from the answer to that model in `lastModels` and call `setError(null)`. If not ok, or the request fails, call `setError` with a text beginning with "Thinking was not changed: ". Either way, then forget the state asked for and call `renderRows(lastModels)`.

### T5 — src/vortex/ui_model_style.py

`src/vortex/ui_model_style.py` exists and is right. Make one edit: in the rule for `#rows td.model`, the minimum width becomes 190px instead of 230px. Change nothing else.

### T6 — src/vortex/ui.py

`src/vortex/ui.py` exists and is right. Make only these edits; change nothing else.

1. Import `THINKING_CSS` and `THINKING_JS` from `.ui_thinking`, after the import from `.ui_model_style`.
2. In the head of the model table (`modelhead`), add a column between Added and Actions: a `<th>` without a class, so not sortable, with the text `Thinking` and the `title` "Off: quicker answers. An app that asks for thinking itself still gets it."
3. The two placeholder rows of that table ("loading…" and "no models in catalog") span 12 columns instead of 11.
4. In `renderRows`, add a cell with `thinkingCell(m)` between the cell with `addedCell(m)` and the line that begins with `var rmBtn`.
5. In the click handler of `rows`, directly before the line `if (act === "remove-model") {`, handle `act` equal to "thinking": call `setThinking(id, on)`, where `on` is true when the button's `aria-checked` is not "true"; then return.
6. At the end, in `UI_PAGE`, put `THINKING_CSS` between `MODEL_CELLS_CSS` and `ENGINE_CSS`, and put `THINKING_JS` directly after `MODEL_CELLS_JS`.
