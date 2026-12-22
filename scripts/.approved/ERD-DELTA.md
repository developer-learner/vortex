# ERD-DELTA v68 — a dropped model does not read "loaded"

## Changed acceptance criteria

- AC-92: background watch and `in_memory` (residency, app).
- AC-93: state, `/v1/models` and chat unchanged for a dropped model (app).
- AC-94: null whenever the answer is not certain (residency).
- AC-95: "dropped" in the model list (ui).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/residency.py` — NEW: `model_in_memory`, `Residency`.
- `src/vortex/app.py` — EDIT: run the watch with the daemon; `in_memory` in rows.
- `src/vortex/ui.py` — EDIT: the status cell.

## Standing invariants these files carry (restated, unchanged)

- Reads of `/api/catalog` and `/v1/models` never contact a model server: the
  watch runs on its own timer, and only while the daemon runs.
- In the page script, `m.` reads only fields `/api/catalog` or
  `/api/discovered-models` returns.

## Test-to-file mapping

* `tests/test_residency.py::test_the_row_is_matched_by_alias`
    -> `src/vortex/residency.py`
* `tests/test_residency.py::test_the_public_id_is_the_name_without_an_alias`
    -> `src/vortex/residency.py`
* `tests/test_residency.py::test_a_model_that_is_loading_again_is_not_called_dropped`
    -> `src/vortex/residency.py`
* `tests/test_residency.py::test_dflash2_runs_on_omlx_and_other_engines_are_never_asked`
    -> `src/vortex/residency.py`
* `tests/test_residency.py::test_nonsense_and_errors_say_nothing`
    -> `src/vortex/residency.py`
* `tests/test_residency.py::test_an_answer_belongs_to_one_process`
    -> `src/vortex/residency.py`
* `tests/test_residency.py::test_the_latest_answer_counts`
    -> `src/vortex/residency.py`
* `tests/test_residency.py::test_a_model_without_a_process_is_not_asked`
    -> `src/vortex/residency.py`
* `tests/test_residency.py::test_one_broken_answer_does_not_stop_the_others`
    -> `src/vortex/residency.py`
* `tests/test_residency.py::test_watching_repeats_until_stopped_and_survives_a_failure`
    -> `src/vortex/residency.py`
* `tests/test_residency_api.py::test_a_dropped_model_is_marked_and_still_answers`
    -> `src/vortex/app.py`
* `tests/test_ui_residency.py::test_a_dropped_model_does_not_read_loaded`
    -> `src/vortex/ui.py`

## Task DAG

Task order: T1 (residency.py) -> T2 (app.py) -> T3 (ui.py)

`src/vortex/app.py` depends on `src/vortex/residency.py`
`src/vortex/ui.py` depends on `src/vortex/app.py`

## Coder briefs (verbatim)

### T1 — src/vortex/residency.py (is the model still in memory)

Create `src/vortex/residency.py` with a one-line module docstring, a logger,
one function and one class.

Imports, in this order, one blank line between groups:
- `from __future__ import annotations`
- `import logging`, `import threading`, `from collections.abc import Callable, Iterable`
- `from .catalog import CatalogEntry`, `from .context_limits import Occupant, OccupantOf`, `from .context_probe import _fetch_json`, `from .lifecycle import SCAN_UNKNOWN`

1. `model_in_memory(entry: CatalogEntry) -> bool | None`. Only the engines
   "omlx" and "mlx-dflash2" report this; every other engine gives None without
   a request. Call `_fetch_json(url)`, which returns the parsed JSON or None,
   with the url made of `entry.chat_endpoint` without its ending
   "/v1/chat/completions" plus "/v1/models/status". In the "models" list of
   that dict find the dict whose "id" equals `entry.upstream_alias or
   entry.public_id`. Return its "loaded" value when that is a bool, except that
   a row with "loaded" false and "is_loading" true gives None. Every other
   answer gives None. Narrow JSON values with `isinstance`.
2. Class `Residency` with `__init__(self, read=model_in_memory, interval:
   float = 5.0)`; `read` is a `Callable` from one `CatalogEntry` to `bool |
   None`. It keeps a dict public id -> (pid, answer) and a `threading.Event`
   for stopping.
   - `check(self, entries: Iterable[CatalogEntry], occupant: OccupantOf) ->
     None`: for each entry get `pid = occupant(entry)`; when it is an `int`,
     store (pid, `read(entry)`). An exception from `read` is logged with
     `logger.exception` and stored as None.
   - `view(self, entry: CatalogEntry, pid: Occupant) -> bool | None`: the
     stored answer when one exists for this public id and `pid` equals its pid
     or `pid is SCAN_UNKNOWN`; otherwise None.
   - `start(self, entries: Callable, occupant: OccupantOf) -> None`: `entries`
     takes no argument and returns a list of `CatalogEntry`; annotate it so.
     Start one daemon thread and return. The thread repeats `check(entries(),
     occupant)`, then waits `interval` seconds on the stop event, until that
     event is set. An exception in one round is logged with `logger.exception`
     and the next round still runs.
   - `stop(self) -> None`: set the stop event.

Self-verify: `check` with pid 7 and an answer False makes `view(entry, 7)`
False and `view(entry, 8)` None; ruff and mypy are clean.

### T2 — src/vortex/app.py (watch and report)

In `src/vortex/app.py`, watch dropped models while the daemon runs and report
them in `GET /api/catalog`.

1. Imports: `from collections.abc import Callable` becomes `from
   collections.abc import AsyncIterator, Callable`; directly after it add
   `from contextlib import asynccontextmanager`. Directly before the
   `from .restart import spawn_relauncher` line add
   `from .residency import Residency`.
2. In `build_app`, directly before the line that creates the `FastAPI` object,
   add `residency = Residency()` and an async context manager named `lifespan`,
   decorated with `@asynccontextmanager`, taking `_app: FastAPI` and returning
   `AsyncIterator[None]`. Before its `yield` it calls `residency.start(...)`
   with a lambda returning the list of catalog entries for which
   `lifecycle.is_verified(e)` is true, and `lifecycle.occupying_pid`. After the
   `yield`, in a `finally`, it calls `residency.stop()`.
3. Pass `lifespan=lifespan` as one more argument to `FastAPI(...)`.
4. In `catalog_view`, each row gets "in_memory" with the value
   `residency.view(e, occupant)`, directly after "ctx_source".

Self-verify: a row of a model that is not running has "in_memory" null; "state"
is as before; ruff and mypy are clean.

### T3 — src/vortex/ui.py (show a dropped model)

In `src/vortex/ui.py`, a served model whose memory was freed reads "dropped".

1. After the `.status-dot.loading` style line add a `.status-dot.dropped` line
   with the same background, `var(--warn)`.
2. In `renderRows`, directly after the `var loading = ...` line, add
   `var dropped = loaded && m.in_memory === false;`. The dot class is
   "dropped" when `dropped`, and otherwise chosen as today.
3. The status cell shows, when `dropped`, the text "dropped" in a span whose
   title is "Its server freed this model's memory. It reloads on the next
   message if there is room."; write the text as its own string literal
   `"dropped"`. Otherwise the cell reads as today.

Self-verify: `var loaded = m.state === "ready";` and the unload button are as
before; a model with `in_memory` null or true still reads "loaded"; ruff is
clean.
