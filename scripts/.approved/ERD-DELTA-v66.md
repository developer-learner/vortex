# ERD-DELTA v66 — remembered limits repair (T4), planning-only

## Changed acceptance criteria

None. Planning-only repair of T4, which failed four times on its brief. T1-T3
are built; T5-T7 stand as frozen before.

Repair diagnosis for `src/vortex/context_limits.py`: attempt 2 labelled an empty estimate "estimated" because the brief did not say what an empty estimate means; the revision fixed that but dropped the SCAN_UNKNOWN rule, so attempt 4 fails one of 11 mapped tests | `Lifecycle.occupying_pid` returns SCAN_UNKNOWN when a port scan was incomplete, and `/api/catalog` passes that value straight to `view`, so an incomplete scan would make a limit flicker away; probe, estimate and GGUF reader are not involved and their mapped tests pass | attempt 4 passes the other 10 tests, mypy and ruff; the incomplete-scan test decides the repair
Repair strategy for `src/vortex/context_limits.py`: keep the present file and make one correction, the stored limit in `view` also applies when `pid is SCAN_UNKNOWN`, with `SCAN_UNKNOWN` imported beside `Lifecycle` and `_ScanState`; give the file a one-line module docstring

## Superseded acceptance criteria

None.

## Changed files

None. The v62 inventory stands.

## Test-to-file mapping

Unchanged from v62.

## Coder briefs (verbatim)

### T4 — src/vortex/context_limits.py (remember and choose)

Create `src/vortex/context_limits.py`.

Imports, in this order, one blank line between groups:
- `from __future__ import annotations`
- `import logging`, `import threading`, `from collections.abc import Callable`
- `from .catalog import Catalog, CatalogEntry`, `from .context_estimate import estimated_limit`, `from .context_probe import reported_limit`, `from .lifecycle import SCAN_UNKNOWN, Lifecycle, _ScanState`

Module type aliases: `Occupant` is `int | None | _ScanState`
(the pid on a port); `Reader` is a `Callable` from one `CatalogEntry` to `int |
None`; `OccupantOf` is a `Callable` from one `CatalogEntry` to `Occupant`.

Class `ContextLimits` with `__init__(self, read=reported_limit,
estimate=estimated_limit, attempts: int = 3, retry_wait: float = 1.0)`; `read`
and `estimate` have type `Reader`. It keeps two
dicts: public id -> (pid, limit), and finished estimates.

1. `remember(self, entry: CatalogEntry, occupant: OccupantOf) -> None` — up to `attempts` times: call `occupant(entry)`; None ends the
   method. When it is a pid, call `read(entry)`; when that gives a limit, call
   `occupant(entry)` again, store (pid, limit) only when it is still the same
   pid, and end. Between attempts wait `retry_wait` seconds with
   `threading.Event().wait`.
2. `start(self, entry, occupant) -> None` — run `remember` in a daemon thread
   and return.
3. `view(self, entry, pid: Occupant) -> tuple[int | None, str]` — the first
   that applies: the stored limit with "reported", when `pid` equals its pid
   or `pid is SCAN_UNKNOWN`; `entry.ctx_size` with "catalog" when set; the
   estimate with "estimated" when it is a number; (None, "unknown").
   Compute each estimate once, None included, keyed by
   (public_id, source_path, tuple(launch_command)).

An exception from `read` or `estimate` counts as None and is logged with
`logger.exception`. Annotate each name once.

Function `cover_running(limits: ContextLimits, catalog: Catalog, lifecycle:
Lifecycle) -> None` — start one daemon thread and return. The thread goes
over `list(catalog.entries)`: call `limits.view(entry, None)`, which
prepares the estimate; then, when `lifecycle.occupying_pid(entry)` is an `int`
`pid` and `lifecycle.sidecars.identifies(entry.public_id, pid)`, call
`limits.start(entry, lifecycle.occupying_pid)`.

Self-verify: after `remember` with pid 7 and a read giving 1000, `view` with pid 7
or `SCAN_UNKNOWN` is (1000, "reported"), with pid 8 it is not; ruff and mypy are clean.
