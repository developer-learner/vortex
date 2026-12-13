# ERD-DELTA v56 — catalog resilience repair 2 (T13), planning-only

## Changed acceptance criteria

None. Planning-only repair: the v55 T1 brief said "append" the set-aside
rows without naming the list, and the coder wrote them under a separate
"rejected" key, which AC-69 does not allow. Its type for that list also failed
mypy. This brief states both. No tests or contracts change.

## Superseded acceptance criteria

None.

## Changed files

None.

## Test-to-file mapping

None.

## Coder briefs (verbatim)

### T1 — src/vortex/catalog.py (replaces)

Add a pydantic model `RejectedEntry` with fields `public_id: str | None = None`, `reason: str`, `raw: object = None`. `raw` is the row as it was in the file, any JSON value. Give `Catalog` a field `rejected: list[RejectedEntry] = Field(default_factory=list)`; the duplicate checks keep looking at `entries` only.

Log through a module logger: add `log = logging.getLogger(__name__)` near the top and call `log.warning("...%s", value)`, never `logging.warning(...)`.

Change only the local-file half of `load_catalog(path, local_path=None)`. Load `path` exactly as today, so a bad config file still raises. Then, when `local_path` exists:
1. Parse it with `json.loads(local_path.read_text(encoding="utf-8"))`. On `ValueError`, or when the result is not a dict whose "entries" value is a list: `os.replace(local_path, local_path.with_name(local_path.name + ".unreadable"))` and add one `RejectedEntry(public_id=None, reason="local catalog unreadable: " + detail + "; moved to " + new name, raw=None)`.
2. Otherwise walk the rows in order. A rejection's `public_id` is the row's "public_id" when the row is a dict and that value is a str, else None. A row that is not a dict, or whose `CatalogEntry.model_validate({**row, "origin": "local"})` raises `ValidationError`, gets reason "invalid entry: " plus the first error's msg. A valid row whose public id is taken gets "duplicate public id " plus the id; one whose port is taken gets "duplicate port " plus the port and " (used by " plus the other id and ")". Taken means used by a config entry or an earlier accepted local row. Every rejected row gets `raw=row`.
3. Build the `Catalog` from config entries then accepted local entries, with `rejected=` the list, and log each rejection.

`save_local_entries(catalog, local_path)`: the file keeps exactly one key, "entries". Build one list annotated `list[object]`: first the `model_dump(mode="json")` of every origin "local" entry, as today, then the `raw` of every rejected entry whose `raw` is not None, unchanged, in order. Write `{"entries": that list}` the same atomic way as today. There is no separate key for rejected rows.

Types must pass `mypy --explicit-package-bases src/`: `raw` is `object`, so any list that receives it is `list[object]`.

Self-check: after a save, "entries" ends with the set-aside rows (a clashing dict, the string "not a row") exactly as written.
