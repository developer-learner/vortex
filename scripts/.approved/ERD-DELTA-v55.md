# ERD-DELTA v55 — catalog resilience repair (T13)

## Changed acceptance criteria

None. This repairs the v54 milestone. The run halted on T1 because of two
TPM defects: the brief typed a set-aside row as a dict, but AC-67 and AC-69
need any JSON value, such as a bare string row, written back unchanged; and
`test_add_keeps_set_aside_rows_in_the_local_file` also read `/api/catalog`'s
`rejected` key, which T2 adds, while it is pinned to `catalog.py`. That
assertion is dropped here; `test_catalog_lists_set_aside_rows_with_reasons`
already covers the key under T2.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/catalog.py` — EDIT: the T1 brief below replaces the v54 brief.
- `src/vortex/app.py` — EDIT: unchanged from v54.
- `src/vortex/ui.py` — EDIT: unchanged from v54.

## Test-to-file mapping

* `tests/test_catalog_rejected_api.py::test_add_keeps_set_aside_rows_in_the_local_file` -> `src/vortex/catalog.py`

## Task DAG

Task order: T1 (catalog.py) -> T2 (app.py) -> T3 (ui.py)

`src/vortex/app.py` depends on `src/vortex/catalog.py`
`src/vortex/ui.py` depends on `src/vortex/app.py`

## Coder briefs (verbatim)

### T1 — src/vortex/catalog.py (replaces)

Add a pydantic model `RejectedEntry` with fields `public_id: str | None = None`, `reason: str`, `raw: object = None`. `raw` holds the row exactly as it was in the file, whatever JSON value it is (a dict, a string, a number). Give `Catalog` a field `rejected: list[RejectedEntry] = Field(default_factory=list)`; the duplicate checks keep looking at `entries` only.

Log through a module logger: add `log = logging.getLogger(__name__)` near the top and call `log.warning("...%s", value)`, never `logging.warning(...)`.

Change only the local-file half of `load_catalog(path, local_path=None)`. Load `path` exactly as today, so a bad config file still raises. Then, when `local_path` exists:
1. Parse it with `json.loads(local_path.read_text(encoding="utf-8"))`. On `ValueError`, or when the result is not a dict whose "entries" value is a list: `os.replace(local_path, local_path.with_name(local_path.name + ".unreadable"))` and add one `RejectedEntry(public_id=None, reason="local catalog unreadable: " + detail + "; moved to " + new name, raw=None)`.
2. Otherwise walk the rows in order. A rejection's `public_id` is the row's "public_id" when the row is a dict and that value is a str, else None. A row that is not a dict, or whose `CatalogEntry.model_validate({**row, "origin": "local"})` raises `ValidationError`, gets reason "invalid entry: " plus the first error's msg. A valid row whose public id is taken gets "duplicate public id " plus the id; one whose port is taken gets "duplicate port " plus the port and " (used by " plus the other id and ")". Taken means used by a config entry or an earlier accepted local row. Every rejected row gets `raw=row`.
3. Build the `Catalog` from config entries then accepted local entries, with `rejected=` the list, and log each rejection.

`save_local_entries(catalog, local_path)`: write the local entries as today, then append the `raw` of every rejected entry whose `raw` is not None, unchanged, in order.

Self-check: a local file holding a clashing dict row and the string "not a row" loads its good rows, and after a save both set-aside rows are back in the file exactly as written.
