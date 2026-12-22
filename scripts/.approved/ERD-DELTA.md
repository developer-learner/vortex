# ERD-DELTA v64 — context probe repair (T1), planning-only

## Changed acceptance criteria

None. Planning-only repair. It also corrects the v63 note, which said every
mapped test was green when T1 failed mypy: the conductor ran attempt 4 and
three of its 18 tests fail as well, from the same cause. T2-T5 stand as frozen
in v63, T6 and T7 as in v62.

Repair diagnosis for `src/vortex/context_probe.py`: attempts 3 and 4 nested the engine table in extra tuples, so mypy rejected it and unpacking it raised ValueError in three tests; attempt 2 skipped the engine page when no row matched | the v62 brief never gave the table's type; its only users, context_estimate (clean_limit) and context_limits (reported_limit), are unwritten and depend on nothing but the two signatures, so no other module is involved | the type named in this brief passes mypy --strict and ruff in a small sample with one key-path helper, and the 18 mapped tests decide the rest
Repair strategy for `src/vortex/context_probe.py`: write the file afresh around one key-path helper; the engine table maps an engine to exactly two items, a page path and one flat tuple of keys, and the engine page is tried whenever the model list gave no limit, for whatever reason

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
