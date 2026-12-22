# ERD-DELTA v63 — context limits, brief corrections, planning-only

## Changed acceptance criteria

None. Planning-only repair of v62, whose T1 halted. The T1 brief asked for a
table holding "the tuple of keys to follow" without giving its shape; the coder
nested it three different ways and failed mypy with every mapped test green.
T1 now names the exact type. Found by checking the later briefs before
re-running: T5 asked for a `noqa` that ruff rejects as unused beside
`logger.exception`, and T1-T4 did not state their sorted import block. T6 and
T7 stand as frozen in v62.

## Superseded acceptance criteria

None.

## Changed files

None. The v62 inventory stands.

## Test-to-file mapping

Unchanged from v62.

## Coder briefs (verbatim)

### T1 — src/vortex/context_probe.py (ask a running server)

Create `src/vortex/context_probe.py`: module docstring, a logger, two public
functions. JSON values are typed `object` and narrowed with `isinstance`.

Imports, in this order, one blank line between groups:
- `from __future__ import annotations`
- `import logging`
- `import httpx`
- `from .catalog import CatalogEntry`

1. `clean_limit(value: object) -> int | None` — return `value` when it is an
   `int` (a `bool` is not one), at least 1 and at most 100_000_000; else None.
2. `reported_limit(entry: CatalogEntry) -> int | None` — the context limit the
   entry's own server reports, or None. It never raises.
   - The server root is `entry.chat_endpoint` with `removesuffix` applied for
     "/v1/chat/completions".
   - GET `<root>/v1/models`. In the JSON object's "data" list, find the dict
     whose "id" equals `entry.upstream_alias or entry.public_id`. In that row
     return the first value `clean_limit` accepts, trying in this order:
     "n_ctx" inside the row's "meta" dict, then "max_model_len", then
     "context_length".
   - When that gives nothing, including when no row matches, two engines have
     a server-wide page. Engine "llama.cpp": GET `<root>/props`,
     "n_ctx" inside "default_generation_settings". Engine "mlx-dspark": GET
     `<root>/health`, "context_window".
   - Keep these two pages in a module-level dict named `_SERVER_PAGES` of type
     `dict[str, tuple[str, tuple[str, ...]]]`: the engine maps to a pair of
     page path and key path. A key path is one flat tuple of strings, walked
     from the outer object inwards: ("default_generation_settings", "n_ctx")
     for llama.cpp and ("context_window",) for mlx-dspark. One helper walks a
     key path through nested dicts and passes the last value to `clean_limit`;
     use the same helper for a row, with ("meta", "n_ctx"),
     ("max_model_len",) and ("context_length",).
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
from the file's header, or None. Standard library only. It never raises.

Imports, in this order, one blank line between groups:
- `from __future__ import annotations`
- `import logging`, `import struct`, `from typing import BinaryIO`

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
functions.

Imports, in this order, one blank line between groups:
- `from __future__ import annotations`
- `import json`, `import logging`, `import re`, `from pathlib import Path`
- `from .catalog import CatalogEntry`, `from .context_probe import clean_limit`, `from .gguf_context import gguf_context_length`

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

Create `src/vortex/context_limits.py`.

Imports, in this order, one blank line between groups:
- `from __future__ import annotations`
- `import logging`, `import threading`, `from collections.abc import Callable`
- `from .catalog import Catalog, CatalogEntry`, `from .context_estimate import estimated_limit`, `from .context_probe import reported_limit`, `from .lifecycle import SCAN_UNKNOWN, Lifecycle, _ScanState`

Module-level type aliases: `Occupant` is `int | None | _ScanState`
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
   and return at once.
3. `view(self, entry, pid: Occupant) -> tuple[int | None, str]` — the first
   that applies: the limit stored for this public id with "reported", when
   `pid` equals its pid or is `SCAN_UNKNOWN`; `entry.ctx_size`
   with "catalog" when set; the estimate with "estimated"; (None, "unknown").
   Work each estimate out once, None included, keyed by
   (public_id, source_path, tuple(launch_command)). This method
   keeps every stored limit.

An exception from `read` or `estimate` counts as None and is logged with
`logger.exception`.

Function `cover_running(limits: ContextLimits, catalog: Catalog, lifecycle:
Lifecycle) -> None` — start one daemon thread and return. The thread goes
over `list(catalog.entries)`: call `limits.view(entry, None)`, which
prepares the estimate; then, when `lifecycle.occupying_pid(entry)` is an `int`
`pid` and `lifecycle.sidecars.identifies(entry.public_id, pid)`, call
`limits.start(entry, lifecycle.occupying_pid)`.

Self-verify: after `remember` with pid 7 and a read giving 1000, `view(entry,
7)` is (1000, "reported") and `view(entry, 8)` is not; ruff and mypy are clean.

### T5 — src/vortex/manager.py (announce readiness)

Let `Manager` in `src/vortex/manager.py` announce a model that became ready.

1. The standard-library import group becomes `import logging`, `import
   threading`, `from collections.abc import Callable`, in that order. Add a
   module-level `logger = logging.getLogger(__name__)` after the imports.
2. `Manager.__init__` gains a last parameter `on_ready`, default None, kept as
   `self._on_ready`. Its type is None or a `Callable` that takes one
   `CatalogEntry` and returns None.
3. Add a method `_announce_ready(self, entry: CatalogEntry) -> None`: when
   `self._on_ready` is set, call it with `entry`. Catch `Exception` around
   that call and log it with `logger.exception`; the linter accepts a broad
   catch that logs this way, so the line carries no `noqa` comment.
4. In the `_work` function inside `load`, call `self._announce_ready(entry)`
   after the `if not ready:` check and directly before the `self.ops.update`
   call that sets `state="ready"`.

Self-verify: a Manager built with three arguments loads as before; an
`on_ready` that raises still ends in state "ready"; a spawn that is not ready
never calls it; ruff and mypy are clean.
