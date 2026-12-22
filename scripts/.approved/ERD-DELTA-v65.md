# ERD-DELTA v65 — GGUF header repair (T2), planning-only

## Changed acceptance criteria

None. Planning-only repair of T2, which failed four times. The T3 and T4 briefs
gain one sentence each about local annotations, the cause of T2's visible
failure. T1 is built; T5-T7 stand as frozen before.

Repair diagnosis for `src/vortex/gguf_context.py`: every attempt annotated the same local variable in three branches, which mypy rejects; running attempt 4 also showed a hidden fault, it moves to the end of the file to measure it and never moves back, so two of six mapped tests fail | the file imports nothing from Vortex and its one user, context_estimate, needs only the signature, so no other module is involved | the six mapped tests cover a header with every kind of value and five damaged files, and mypy covers the annotations
Repair strategy for `src/vortex/gguf_context.py`: write the file afresh around the `_Header` class; take the size before opening, keep position only in the stream, move only in `skip`, and annotate signatures only

## Superseded acceptance criteria

None.

## Changed files

None. The v62 inventory stands.

## Test-to-file mapping

Unchanged from v62.

## Coder briefs (verbatim)

### T2 — src/vortex/gguf_context.py (a GGUF file's own size)

Create `src/vortex/gguf_context.py` with one public function
`gguf_context_length(path: str) -> int | None`: the model's context length
from the file's header, or None. Standard library only. It never raises.

Imports, in this order, one blank line between groups:
- `from __future__ import annotations`
- `import logging`, `import os`, `import struct`, `from typing import BinaryIO`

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

Put the reading in one small class `_Header`, made from the open stream and the
file size. The stream's own position is the only position kept.
- `take(self, count: int) -> bytes`: exactly `count` bytes from the current
  position; `ValueError` when `count` is above 1_000_000 or the file ends early.
- `number(self, layout: str) -> int`: one integer in that `struct` layout, for
  example "<Q".
- `skip(self, count: int) -> None`: move forward by `count` bytes; `ValueError`
  when that passes the file size. This is the only place that calls `seek`.
- `skip_value(self, kind: int) -> None`: skip one value of that type.

Get the size with `os.path.getsize(path)` before opening the file, so reading
starts at byte 0. A type number not in the list, and an array inside an array,
raise `ValueError`. Function signatures carry annotations; local variables are
plain assignments whose types mypy infers.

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
Local variables are plain assignments whose types mypy infers.

Self-verify: ["splash", "--max-context", "128K"] gives 131072; ["bash", "-c",
"exec serve"] gives None; a folder whose config.json is {"text_config":
{"max_position_embeddings": 262144}} gives 262144; ruff and mypy are clean.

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
   that applies: the limit stored for this public id with "reported", when
   `pid` equals its pid or is `SCAN_UNKNOWN`; `entry.ctx_size`
   with "catalog" when set; the estimate with "estimated"; (None, "unknown").
   Compute each estimate once, None included, keyed by
   (public_id, source_path, tuple(launch_command)). This method
   keeps every stored limit.

An exception from `read` or `estimate` counts as None and is logged with
`logger.exception`. Annotate each name once.

Function `cover_running(limits: ContextLimits, catalog: Catalog, lifecycle:
Lifecycle) -> None` — start one daemon thread and return. The thread goes
over `list(catalog.entries)`: call `limits.view(entry, None)`, which
prepares the estimate; then, when `lifecycle.occupying_pid(entry)` is an `int`
`pid` and `lifecycle.sidecars.identifies(entry.public_id, pid)`, call
`limits.start(entry, lifecycle.occupying_pid)`.

Self-verify: after `remember` with pid 7 and a read giving 1000, `view(entry,
7)` is (1000, "reported") and `view(entry, 8)` is not; ruff and mypy are clean.
