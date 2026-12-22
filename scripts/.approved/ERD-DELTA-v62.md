# ERD-DELTA v62 — context limit for every model

Four small NEW modules own the new knowledge, so the edits to the existing
files stay small. Dependency direction: `context_probe` and `gguf_context`
know nothing of the rest; `context_estimate` uses both; `context_limits` uses
the probe, the estimate and `lifecycle`; `app` wires them. `manager` gains a
neutral hook and imports none of them.

## Changed acceptance criteria

- AC-80: limit read once when ready, and at startup (context_probe, context_limits, manager, app).
- AC-81: row matched by alias; trained size never used (context_probe).
- AC-82: catalog value next (context_limits).
- AC-83: estimate from launch command, then files (gguf_context, context_estimate).
- AC-84: unknown stays unknown (context_limits).
- AC-85: a bad server blocks nothing (context_probe, context_limits, manager, app).
- AC-86: a limit belongs to one process (context_limits).
- AC-87: reads never reach the model server or change the catalog (context_limits, app).
- AC-88: Context column (ui).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/context_probe.py` — NEW: `clean_limit`, `reported_limit`.
- `src/vortex/gguf_context.py` — NEW: `gguf_context_length`.
- `src/vortex/context_estimate.py` — NEW: `launch_limit`, `estimated_limit`.
- `src/vortex/context_limits.py` — NEW: `ContextLimits`, `cover_running`.
- `src/vortex/manager.py` — EDIT: optional `on_ready` hook.
- `src/vortex/app.py` — EDIT: wiring; `ctx_size` and `ctx_source` in `/api/catalog`.
- `src/vortex/ui.py` — EDIT: Context column.

## Standing invariants these files carry (restated, unchanged)

- Steady reads of `/api/catalog` and `/v1/models` never contact a model server.
- `Manager(catalog, lifecycle, ops)` keeps working with three arguments.
- In the page script, `m.` reads only fields `/api/catalog` or
  `/api/discovered-models` returns, and `s.` only `/api/status` fields.
- Only a port held by a process its sidecar identifies belongs to Vortex.

## Test-to-file mapping

* `tests/test_context_probe.py::test_omlx_row_is_matched_by_alias_not_by_position`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_a_server_that_does_not_list_the_model_reports_nothing`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_public_id_is_the_name_when_there_is_no_alias`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_splash_and_mtplx_shape`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_context_length_alone_is_enough`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_an_unusable_field_does_not_hide_a_usable_one`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_llama_cpp_uses_the_running_size_not_the_trained_size`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_llama_cpp_props_answer_when_the_listed_name_differs`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_the_trained_size_alone_is_not_a_reported_limit`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_dspark_reports_on_its_health_page`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_server_wide_pages_are_not_believed_for_other_engines`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_vmlx_reports_no_limit`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_only_plausible_whole_numbers_are_limits`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_nonsense_answers_report_nothing`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_an_answer_that_is_not_json_reports_nothing`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_an_error_status_reports_nothing`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_a_server_that_is_down_reports_nothing`
    -> `src/vortex/context_probe.py`
* `tests/test_context_probe.py::test_a_slow_server_is_given_up_on`
    -> `src/vortex/context_probe.py`
* `tests/test_gguf_context.py::test_reads_the_context_length_past_every_other_kind_of_value`
    -> `src/vortex/gguf_context.py`
* `tests/test_gguf_context.py::test_reads_a_64_bit_value`
    -> `src/vortex/gguf_context.py`
* `tests/test_gguf_context.py::test_the_rope_scaling_original_length_is_not_the_context_length`
    -> `src/vortex/gguf_context.py`
* `tests/test_gguf_context.py::test_a_file_that_is_not_gguf_gives_nothing`
    -> `src/vortex/gguf_context.py`
* `tests/test_gguf_context.py::test_a_missing_file_gives_nothing`
    -> `src/vortex/gguf_context.py`
* `tests/test_gguf_context.py::test_damaged_files_give_nothing`
    -> `src/vortex/gguf_context.py`
* `tests/test_context_estimate.py::test_every_engines_launch_flag_is_understood`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_splash_size_suffixes`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_a_flag_without_a_usable_size_is_ignored`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_launch_settings_beat_the_model_files`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_model_folder_config`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_the_text_model_wins_over_the_outer_config`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_gguf_file_and_gguf_folder`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_model_path_comes_from_the_command_when_there_is_no_source_path`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_model_dir_is_used_directly_or_through_the_alias`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_a_draft_model_is_never_the_model`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_unusable_files_give_nothing`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_estimate.py::test_nothing_to_go_on_gives_nothing`
    -> `src/vortex/context_estimate.py`
* `tests/test_context_limits.py::test_the_order_is_reported_then_catalog_then_estimate_then_unknown`
    -> `src/vortex/context_limits.py`
* `tests/test_context_limits.py::test_a_reported_limit_belongs_to_one_process`
    -> `src/vortex/context_limits.py`
* `tests/test_context_limits.py::test_an_incomplete_scan_keeps_the_last_known_limit`
    -> `src/vortex/context_limits.py`
* `tests/test_context_limits.py::test_a_relaunch_replaces_the_limit`
    -> `src/vortex/context_limits.py`
* `tests/test_context_limits.py::test_an_answer_is_dropped_when_the_process_changed_meanwhile`
    -> `src/vortex/context_limits.py`
* `tests/test_context_limits.py::test_a_failed_read_is_tried_again_a_few_times_only`
    -> `src/vortex/context_limits.py`
* `tests/test_context_limits.py::test_nothing_is_read_when_nothing_is_running`
    -> `src/vortex/context_limits.py`
* `tests/test_context_limits.py::test_a_reader_or_estimator_that_breaks_is_contained`
    -> `src/vortex/context_limits.py`
* `tests/test_context_limits.py::test_start_does_not_wait_for_the_server`
    -> `src/vortex/context_limits.py`
* `tests/test_context_limits.py::test_an_estimate_is_worked_out_once`
    -> `src/vortex/context_limits.py`
* `tests/test_context_limits.py::test_a_readded_model_with_another_command_gets_its_own_estimate`
    -> `src/vortex/context_limits.py`
* `tests/test_manager_on_ready.py::test_on_ready_receives_the_entry_that_became_ready`
    -> `src/vortex/manager.py`
* `tests/test_manager_on_ready.py::test_a_failed_load_is_not_announced`
    -> `src/vortex/manager.py`
* `tests/test_manager_on_ready.py::test_an_on_ready_that_breaks_never_fails_the_load`
    -> `src/vortex/manager.py`
* `tests/test_manager_on_ready.py::test_on_ready_is_optional`
    -> `src/vortex/manager.py`
* `tests/test_context_api.py::test_a_new_model_on_a_known_engine_gets_its_limit`
    -> `src/vortex/app.py`
* `tests/test_context_api.py::test_the_running_server_beats_the_catalog_until_it_stops`
    -> `src/vortex/app.py`
* `tests/test_context_api.py::test_a_relaunch_with_a_different_limit_shows_the_new_one`
    -> `src/vortex/app.py`
* `tests/test_context_api.py::test_a_model_already_running_when_vortex_starts`
    -> `src/vortex/app.py`
* `tests/test_context_api.py::test_a_process_vortex_does_not_own_is_not_asked`
    -> `src/vortex/app.py`
* `tests/test_context_api.py::test_two_models_each_get_their_own_limit_from_shared_lists`
    -> `src/vortex/app.py`
* `tests/test_context_api.py::test_a_hanging_limit_page_blocks_nothing`
    -> `src/vortex/app.py`
* `tests/test_context_api.py::test_a_nonsense_answer_falls_back`
    -> `src/vortex/app.py`
* `tests/test_context_api.py::test_reading_the_catalog_never_asks_the_model_server`
    -> `src/vortex/app.py`
* `tests/test_ui_context.py::test_the_model_list_has_a_sortable_context_column`
    -> `src/vortex/ui.py`
* `tests/test_ui_context.py::test_placeholder_rows_span_the_wider_table`
    -> `src/vortex/ui.py`
* `tests/test_ui_context.py::test_the_cell_marks_estimates_and_unknowns`
    -> `src/vortex/ui.py`
* `tests/test_ui_context.py::test_sizes_are_shortened_in_thousands_and_millions`
    -> `src/vortex/ui.py`

## Task DAG

Task order: T1 (context_probe.py) -> T2 (gguf_context.py) -> T3 (context_estimate.py) -> T4 (context_limits.py) -> T5 (manager.py) -> T6 (app.py) -> T7 (ui.py)

`src/vortex/context_estimate.py` depends on `src/vortex/context_probe.py`
`src/vortex/context_estimate.py` depends on `src/vortex/gguf_context.py`
`src/vortex/context_limits.py` depends on `src/vortex/context_estimate.py`
`src/vortex/app.py` depends on `src/vortex/context_limits.py`
`src/vortex/app.py` depends on `src/vortex/manager.py`
`src/vortex/ui.py` depends on `src/vortex/app.py`

## Coder briefs (verbatim)

### T1 — src/vortex/context_probe.py (ask a running server)

Create `src/vortex/context_probe.py`: module docstring, a logger, two public
functions. Imports: `logging`, `httpx`, `CatalogEntry` from `.catalog`. JSON
values are typed `object` and narrowed with `isinstance`.

1. `clean_limit(value: object) -> int | None` — return `value` when it is an
   `int` (a `bool` is not one), at least 1 and at most 100_000_000; else None.
2. `reported_limit(entry: CatalogEntry) -> int | None` — the context limit the
   entry's own server reports, or None. It never raises.
   - The server root is `entry.chat_endpoint` without its ending
     "/v1/chat/completions".
   - GET `<root>/v1/models`. In the JSON object's "data" list, find the dict
     whose "id" equals `entry.upstream_alias or entry.public_id`. In that row
     return the first value `clean_limit` accepts, trying in this order:
     "n_ctx" inside the row's "meta" dict, then "max_model_len", then
     "context_length".
   - When that gives nothing, two engines have a server-wide page. For
     `entry.engine == "llama.cpp"`: GET `<root>/props` and use "n_ctx" inside
     its "default_generation_settings" dict. For `entry.engine ==
     "mlx-dspark"`: GET `<root>/health` and use "context_window". Keep these
     two in a module-level dict keyed by engine, holding the page path and the
     tuple of keys to follow.
   - Every other engine ends with None.

Every GET uses a 2-second timeout. A connection error, a timeout, a status
other than 200, an answer that is not JSON, or a value of another type than
expected counts as "nothing found": log it with `logger.info` and carry on.
Catch `httpx.HTTPError` and `ValueError`.

Self-verify: a row {"id": alias, "meta": {"n_ctx": 65536, "n_ctx_train":
1048576}} gives 65536; the same row without "n_ctx" gives None; a list that
lacks the alias gives None for engine "omlx"; ruff and mypy are clean.

### T2 — src/vortex/gguf_context.py (a GGUF file's own size)

Create `src/vortex/gguf_context.py` with one public function
`gguf_context_length(path: str) -> int | None`: the model's context length
from the file's header, or None. Standard library only (`logging`, `struct`,
`BinaryIO` from `typing`). It never raises.

The header, all little-endian: 4 bytes b"GGUF"; uint32 version; uint64 tensor
count; uint64 pair count; then that many key/value pairs. A pair is a text
key, a uint32 type number, and the value. A text is a uint64 byte length
followed by UTF-8 bytes. Value types and byte sizes: 0 uint8 1, 1 int8 1,
2 uint16 2, 3 int16 2, 4 uint32 4, 5 int32 4, 6 float32 4, 7 bool 1, 8 text,
9 array, 10 uint64 8, 11 int64 8, 12 float64 8. An array is a uint32 element
type, a uint64 element count, then the elements.

Walk the pairs in order. The wanted key ends with ".context_length" and
contains exactly one "."; its value has type 4, 5, 10 or 11. Return that value
when it is above 0. Skip every other value by moving forward in the file:
fixed-size values and arrays of them in one `seek`, texts by their length,
arrays of texts one element at a time.

Read through one helper that reads exactly n bytes and raises `ValueError`
when n is above 1_000_000 or the file ends early. When skipping, raise
`ValueError` when the new position would pass the end of the file. A type
number not in the list, and an array inside an array, also raise `ValueError`.
In `gguf_context_length`, catch `OSError`, `ValueError` and `struct.error`,
log with `logger.info`, and return None. A wrong magic gives None.

Self-verify: a header whose only pair is "llama.context_length", uint32, 8192
gives 8192; an empty file, a missing file and a text length of 2**63 each give
None; ruff and mypy are clean.

### T3 — src/vortex/context_estimate.py (work a limit out)

Create `src/vortex/context_estimate.py`: module docstring, logger, two public
functions. Imports: `json`, `logging`, `re`, `Path` from `pathlib`,
`CatalogEntry` from `.catalog`, `clean_limit` from `.context_probe`,
`gguf_context_length` from `.gguf_context`.

1. `launch_limit(command: list[str]) -> int | None` — the size written in a
   launch command. Flags: "--ctx-size", "-c", "--max-context",
   "--context-window", "--max-prompt-tokens". The size is the next item, or
   the text after "=" for "--flag=size". A size is digits with an optional K
   or M in either case: K multiplies by 1024, M by 1_000_000. Return the first
   flag's size that `clean_limit` accepts; a flag with any other text, with 0,
   or at the end of the command is passed over. None when no flag fits.
2. `estimated_limit(entry: CatalogEntry) -> int | None` — return
   `launch_limit(entry.launch_command)` when it is not None. Otherwise try
   these model paths in order and return the first size found, else None:
   - `entry.source_path`;
   - the item after "--model" or "-m" when it is an absolute path;
   - the item after "--model-dir";
   - that "--model-dir" folder joined with `entry.upstream_alias or
     entry.public_id`.

The size of one path:
- a file ending ".gguf": `clean_limit(gguf_context_length(path))`;
- a folder holding "config.json": parse it. Look first in its "text_config"
  dict, then in the outer dict, for the first value `clean_limit` accepts
  under "max_position_embeddings", "model_max_length", "max_sequence_length",
  "seq_length", "context_length", in that order;
- a folder without "config.json": the first ".gguf" file by name whose name
  does not start with "mmproj", read as above;
- anything else: None.

`OSError` and `ValueError` while reading a path are logged with `logger.info`
and count as nothing found for that path. Neither function raises.

Self-verify: ["splash", "--max-context", "128K"] gives 131072; ["bash", "-c",
"exec serve"] gives None; a folder whose config.json is {"text_config":
{"max_position_embeddings": 262144}} gives 262144; ruff and mypy are clean.

### T4 — src/vortex/context_limits.py (remember and choose)

Create `src/vortex/context_limits.py`. Imports: `logging`, `threading`,
`Callable` from `collections.abc`, `Catalog` and `CatalogEntry` from
`.catalog`, `estimated_limit` from `.context_estimate`, `reported_limit` from
`.context_probe`, and `SCAN_UNKNOWN`, `Lifecycle`, `_ScanState` from
`.lifecycle`. Define three module-level type aliases: `Occupant` is `int | None | _ScanState`
(the pid on a port); `Reader` is a `Callable` from one `CatalogEntry` to `int |
None`; `OccupantOf` is a `Callable` from one `CatalogEntry` to `Occupant`.

Class `ContextLimits` with `__init__(self, read=reported_limit,
estimate=estimated_limit, attempts: int = 3, retry_wait: float = 1.0)`; `read`
and `estimate` have type `Reader`. It keeps a dict
public id -> (pid, limit) and a dict of finished estimates.

1. `remember(self, entry: CatalogEntry, occupant: OccupantOf) -> None` — up to `attempts` times: call `occupant(entry)`; None ends the
   method. When it is a pid, call `read(entry)`; when that gives a limit, call
   `occupant(entry)` again, store (pid, limit) only when it is still the same
   pid, and end the method. Between two attempts wait `retry_wait` seconds
   with `threading.Event().wait`.
2. `start(self, entry, occupant) -> None` — run `remember` in a daemon thread
   and return at once.
3. `view(self, entry, pid: Occupant) -> tuple[int | None, str]` — the first
   that applies: the stored limit with "reported" when one is stored for this
   public id and `pid` equals its pid or is `SCAN_UNKNOWN`; `entry.ctx_size`
   with "catalog" when set; the estimate with "estimated"; (None, "unknown").
   Work each estimate out once, None included, and keep it under the key
   (public_id, source_path, tuple(launch_command)). Stored limits stay in
   place here.

An exception from `read` or `estimate` is logged with `logger.exception` and
counts as None.

Function `cover_running(limits: ContextLimits, catalog: Catalog, lifecycle:
Lifecycle) -> None` — start one daemon thread and return at once. The thread
goes over `list(catalog.entries)`: call `limits.view(entry, None)` so the
estimate is ready; get `pid = lifecycle.occupying_pid(entry)`; when it is an
`int` and `lifecycle.sidecars.identifies(entry.public_id, pid)`, call
`limits.start(entry, lifecycle.occupying_pid)`.

Self-verify: after `remember(entry, lambda e: 7)` with a read giving 1000,
`view(entry, 7)` is (1000, "reported") and `view(entry, 8)` is not "reported";
ruff and mypy are clean.

### T5 — src/vortex/manager.py (announce readiness)

Let `Manager` in `src/vortex/manager.py` announce a model that became ready.

1. Add `import logging` and `from collections.abc import Callable`, and a
   module-level `logger = logging.getLogger(__name__)` after the imports.
2. `Manager.__init__` gains a last parameter `on_ready`, default None, kept as
   `self._on_ready`. Its type is None or a `Callable` that takes one
   `CatalogEntry` and returns None.
3. Add a method `_announce_ready(self, entry: CatalogEntry) -> None`: when
   `self._on_ready` is set, call it with `entry`. Catch `Exception` around
   that call and log it with `logger.exception`, with the comment
   `# noqa: BLE001 — a listener must never fail a finished load` on the
   `except` line.
4. In the `_work` function inside `load`, call `self._announce_ready(entry)`
   after the `if not ready:` check and directly before the `self.ops.update`
   call that sets `state="ready"`.

Self-verify: a Manager built with three arguments loads as before; an
`on_ready` that raises still ends in state "ready"; a spawn that is not ready
never calls it; ruff and mypy are clean.

### T6 — src/vortex/app.py (limits in the catalog answer)

Report each model's context limit in `GET /api/catalog`, in
`src/vortex/app.py`.

1. Add `from .context_limits import ContextLimits, cover_running` directly
   after the `from .catalog_routes import register_catalog_routes` line.
2. In `build_app`, directly before the line that creates `manager`, add
   `limits = ContextLimits()`. Pass one more keyword argument to `Manager`:
   `on_ready`, a lambda taking `entry` that calls
   `limits.start(entry, lifecycle.occupying_pid)`.
3. Directly after the `log_stale_sidecars(sidecars, catalog)` line, add
   `cover_running(limits, catalog, lifecycle)`.
4. In `catalog_view`, build the rows in a `for e in catalog.entries` loop that
   appends to a list named `rows`, and return it under "entries" beside the
   unchanged "rejected" value. For each entry call
   `occupant = lifecycle.occupying_pid(e)` once and
   `ctx_size, ctx_source = limits.view(e, occupant)`. Each row holds
   `**e.model_dump()` first, then "ctx_size" and "ctx_source" with these two
   values, then "state" and "publisher" as today, and "port_pid" as
   `as_pid(occupant)`.

Self-verify: every row of `/api/catalog` has "ctx_source"; an entry with no
size, no usable files and no running server gives null and "unknown"; "state",
"port_pid", "publisher" and "rejected" are as before; ruff and mypy are clean.

### T7 — src/vortex/ui.py (Context column)

Add a Context column to the model list in `src/vortex/ui.py` (the table whose
header has id "modelhead" and whose rows `renderRows` builds).

1. In that header, directly after the `data-col="size"` line, add
   `<th class="sortable" data-col="context">Context</th>`.
2. The table is now ten columns wide: change `colspan="9"` to `colspan="10"`
   in its "loading…" row and in the "no models in catalog" row.
3. In `sortValue`, after the "size" line, add a line for `col === "context"`
   that returns `Number(m.ctx_size)` when `m.ctx_size != null`, else null.
4. Directly before `function renderRows(models)`, add two functions, each
   starting with two spaces of indent like its neighbours:
   - `function contextLabel(n)`: below 1000 the number as text; below 999500
     the number divided by 1000, rounded, followed by "K"; otherwise the
     number of millions rounded to one decimal, followed by "M". 131072 gives
     "131K", 1048576 gives "1M", 1500000 gives "1.5M".
   - `function contextCell(m)`: when `m.ctx_size == null`, return
     `<span class="dim">unknown</span>`. When `m.ctx_source === "estimated"`,
     return the label followed by a space and `<span class="dim">est.</span>`,
     the whole wrapped in a span with title "Estimated, not confirmed by a
     running server". Otherwise return the label in a span whose title is
     "Reported by the running server" for "reported" and "From the catalog"
     for any other source.
5. In `renderRows`, directly after the line that adds the
   `m.ram_estimate_gb` cell, add `html += "<td>" + contextCell(m) + "</td>";`.

Self-verify: header and row both have ten cells, with Context between Size and
Endpoint in both; `colspan="9"` no longer appears in the file; ruff is clean.
