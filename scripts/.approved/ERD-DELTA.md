# ERD-DELTA v54 — catalog resilience (T13)

## Changed acceptance criteria

AC-66 and AC-67 set aside a duplicate or invalid row of
`config/catalog.local.json` instead of stopping startup. Config entries come
before every local row, and local rows are checked in file order, so the
earlier entry wins. AC-68 moves an unreadable local file aside and starts with
the config entries. AC-69 writes set-aside rows back unchanged on every save.
AC-70 adds a `rejected` list to `/api/catalog`. AC-71 shows that list on the
dashboard.

## Superseded acceptance criteria

AC-35, its local-file half only: local rows are no longer "rejected exactly as
config entries are". Duplicates inside `config/catalog.json` still stop
startup. The frozen test
`tests/test_catalog_local.py::test_local_entries_colliding_with_config_are_rejected`
is replaced by `test_local_rows_colliding_with_config_are_set_aside`.

## Changed files

- `src/vortex/catalog.py` — EDIT: `RejectedEntry`, `Catalog.rejected`,
  tolerant local merge in `load_catalog`, `save_local_entries` keeps
  set-aside rows.
- `src/vortex/app.py` — EDIT: `/api/catalog` gains the `rejected` list.
- `src/vortex/ui.py` — EDIT: the "Not loaded from catalog.local.json"
  section.

The add, add-new and remove routes in `src/vortex/catalog_routes.py` need no
change: they save through `save_local_entries(catalog, path)` with the live
catalog, which now carries `rejected`.

## Test-to-file mapping

* `tests/test_catalog_local.py::test_local_rows_colliding_with_config_are_set_aside` -> `src/vortex/catalog.py`
* `tests/test_catalog_local.py::test_earlier_local_row_wins_a_local_collision` -> `src/vortex/catalog.py`
* `tests/test_catalog_local.py::test_invalid_local_rows_are_set_aside` -> `src/vortex/catalog.py`
* `tests/test_catalog_local.py::test_a_clean_local_file_sets_nothing_aside` -> `src/vortex/catalog.py`
* `tests/test_catalog_local.py::test_unreadable_local_file_is_moved_aside` -> `src/vortex/catalog.py`
* `tests/test_catalog_local.py::test_local_file_without_an_entries_list_is_moved_aside` -> `src/vortex/catalog.py`
* `tests/test_catalog_local.py::test_save_writes_set_aside_rows_back_unchanged` -> `src/vortex/catalog.py`
* `tests/test_catalog_local.py::test_save_after_an_unreadable_file_keeps_the_moved_copy` -> `src/vortex/catalog.py`
* `tests/test_catalog_rejected_api.py::test_add_keeps_set_aside_rows_in_the_local_file` -> `src/vortex/catalog.py`
* `tests/test_catalog_rejected_api.py::test_healthy_local_entry_is_served_beside_a_set_aside_row` -> `src/vortex/catalog.py`
* `tests/test_catalog_rejected_api.py::test_catalog_lists_set_aside_rows_with_reasons` -> `src/vortex/app.py`
* `tests/test_catalog_rejected_api.py::test_catalog_rejected_is_empty_when_every_row_loads` -> `src/vortex/app.py`
* `tests/test_ui_rejected_rows.py::test_page_has_a_hidden_rejected_section` -> `src/vortex/ui.py`
* `tests/test_ui_rejected_rows.py::test_renderer_titles_and_lists_each_row_escaped` -> `src/vortex/ui.py`
* `tests/test_ui_rejected_rows.py::test_renderer_hides_the_section_when_the_list_is_empty` -> `src/vortex/ui.py`
* `tests/test_ui_rejected_rows.py::test_catalog_poll_feeds_the_renderer` -> `src/vortex/ui.py`

## Task DAG

Task order: T1 (catalog.py) -> T2 (app.py) -> T3 (ui.py)

`src/vortex/app.py` depends on `src/vortex/catalog.py`
`src/vortex/ui.py` depends on `src/vortex/app.py`

## Coder briefs (verbatim)

### T1 — src/vortex/catalog.py (set aside bad local rows)

Add a pydantic model `RejectedEntry` with fields `public_id: str | None = None`, `reason: str`, `raw: dict[str, object] | None = None`. Give `Catalog` a field `rejected: list[RejectedEntry] = Field(default_factory=list)`; the duplicate checks keep looking at `entries` only.

Change only the local-file half of `load_catalog(path, local_path=None)`. Load `path` exactly as today, so a bad config file still raises. Then, when `local_path` exists:
1. Parse it with `json.loads(local_path.read_text(encoding="utf-8"))`. On `ValueError`, or when the result is not a dict whose "entries" value is a list: `os.replace(local_path, local_path.with_name(local_path.name + ".unreadable"))` and add one `RejectedEntry(public_id=None, reason="local catalog unreadable: <detail>; moved to <name>.unreadable", raw=None)`.
2. Otherwise walk the rows in order. `public_id` for a rejection is the row's "public_id" when the row is a dict and that value is a str, else None. A row that is not a dict, or whose `CatalogEntry.model_validate({**row, "origin": "local"})` raises `ValidationError`, gets reason "invalid entry: <first error msg>". A valid row whose public id is already taken gets "duplicate public id <id>"; one whose port is taken gets "duplicate port <port> (used by <other id>)". Taken means used by a config entry or an earlier accepted local row. Rejected rows keep `raw=row`.
3. Build the `Catalog` from config entries then accepted local entries, with `rejected=` the list. Log each rejection with `logging` at warning level using `%s` arguments.

`save_local_entries(catalog, local_path)`: after the local entries, append the `raw` of every rejected entry whose `raw` is not None, unchanged. Everything else in the file stays as it is.

Self-check: a config row and a local row on the same port leave the config row loaded and one rejection mentioning "duplicate port".

### T2 — src/vortex/app.py (rejected list on /api/catalog)

In the `GET /api/catalog` handler, add a top-level key `"rejected"` beside the existing `"entries"` key of the response. Its value is `[{"public_id": r.public_id, "reason": r.reason} for r in catalog.rejected]`, using the catalog object the handler already reads, so it is an empty list when nothing was set aside. Do not include `raw`. Leave the `entries` rows and every other route unchanged.

Self-check: the response for a catalog with no rejected rows is the old response plus `"rejected": []`.

### T3 — src/vortex/ui.py (Not loaded section)

Add one container directly above the catalog table: `<div id="rejectedrows" class="rejected" hidden></div>`.

Add this function beside the other render functions:
`function renderRejected(list) {` — get `document.getElementById("rejectedrows")`; when `list` is missing or empty set `.hidden = true`, clear its innerHTML and return. Otherwise build `"<strong>Not loaded from catalog.local.json</strong><ul>"`, then for each item `var rj = list[i];` add `"<li>" + esc(rj.public_id || "whole file") + ": " + esc(rj.reason) + "</li>"`, close the list, assign innerHTML, and set `.hidden = false`.

In the code that handles the `/api/catalog` response (where it reads `.entries`), add a call `renderRejected(data.rejected)`, written with whatever name that code already uses for the parsed response in place of `data`.

Use `rj` for these rows; the names `m` and `s` are reserved for catalog and status fields. Add CSS `.rejected { color: #f0b429; margin: 8px 0; }` with the other styles.

Self-check: `renderRejected` appears at least twice in the page, and the container starts hidden.
