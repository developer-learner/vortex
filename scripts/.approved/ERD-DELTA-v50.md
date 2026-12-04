# ERD-DELTA v50 — MTPLX packs in Discovered models and Add (briefs re-authored)

v49 makes an MTPLX pack (`~/.mtplx/models/<Owner>--<Name>/`) a discovered model
and lets Add turn it into an `mtplx quickstart` catalog entry. Two small NEW
modules own the new knowledge (the pack scan; the entry shape) so the edits to
the existing files stay small. Every file carries a verbatim brief; the plan is
synthesized mechanically.

v50 revision (TPM, 2026-12-04) — a planning-only repair: the ACs, tests,
contracts, inventory and DAG are v49's, unchanged. The coder briefs below are
re-authored as behavior and exact names only and supersede v49's (which
carried implementation code, against D-221). The three carried
`test_discovered_models_api.py` node-ids the v49 re-freeze put in the
milestone are now pinned (to `src/vortex/app.py`), so the plan synthesizes
with no EM call. The launch flags were checked against the real CLI on
2026-12-04: `mtplx quickstart --help` (mtplx 2.13.3) lists `--model`,
`--host` (default 127.0.0.1), `--port` and `--model-id`; the capture is
declared at the next behavioral freeze. Two spec decisions no AC pinned: an
added MTPLX entry's `quant` is the discovered model's `quantization` (`None`
for a pack row); a pack with no size gets no RAM estimate and is not
exclusive. Label formatting (display name, quant label, short public id,
publisher) is deferred to the next milestone.

## Changed acceptance criteria

New criteria introduced by this milestone (PRD v49):

- AC-53: pack folder -> row (mtplx_packs.py).
- AC-54: incomplete / contract-less / mis-named folders skipped (mtplx_packs.py).
- AC-55: dashboard discovery = LM Studio rows then pack rows, fmt/source "mtplx" (discovery.py, mtplx_packs.py, app.py).
- AC-56: pack in_catalog by key, folder, or repo id in a launch command (discovery.py).
- AC-57: Add on a pack -> mtplx quickstart entry (mtplx_entry.py, catalog_synth.py).
- AC-58: missing cache -> no pack rows; unreadable config -> no architecture (mtplx_packs.py).
- AC-59: a pack already launched by repo id or served from its folder is refused (catalog_synth.py).

## Superseded acceptance criteria

None superseded; two frozen pins are narrowed by deliberate policy changes:

- The v39 CEO policy pin `tests/test_catalog_synth.py::test_port_range_and_binaries_are_the_ceo_policy`
  now expects `RUNTIME_BINARIES` keys `{"mlx", "gguf", "mtplx"}` with
  `"mtplx": "/opt/homebrew/bin/mtplx"` (CEO, 2026-12-04). PORT_RANGE is unchanged.
- The v32 pin `tests/test_discovered_models_api.py::test_build_app_defaults_to_real_model_discovery`
  now expects `vortex.mtplx_packs.discover_all_models` as build_app's default
  `model_discovery` (AC-55). It imports that symbol inside the test so the rest
  of the carried file still collects before the module exists.

## Changed files

- `src/vortex/discovery.py` — EDIT: `discover_models` gains `mtplx=None`.
- `src/vortex/mtplx_entry.py` — NEW: `repo_id_for`, `mtplx_entry`.
- `src/vortex/mtplx_packs.py` — NEW: `MTPLX_MODELS_ROOT`, `mtplx_rows`, `discover_all_models`.
- `src/vortex/catalog_synth.py` — EDIT: mtplx binary, repo-id refusal, mtplx branch.
- `src/vortex/app.py` — EDIT: default discovery is `discover_all_models`.

## Standing invariants these files carry (restated, unchanged)

- `discovery.py` imports only the stdlib roots in `tests/test_discovery.py::ALLOWED_IMPORT_ROOTS`
  plus pydantic/httpx: it must NOT import the new modules (the pack scan is
  injected as the `mtplx` callable). `WRAPPER_SPECS` / `REGISTRY_ORDER` are untouched.
- `DiscoveredModel`'s fields are unchanged (the wire-schema test pins the exact set):
  a pack's repo id is derived from its folder, never stored on the model.
- `discover_models` without `mtplx` behaves exactly as before.
- `PORT_RANGE` stays `range(8200, 8300)`; an un-nameable key is still a
  SynthesisError (422); RAM is plain GiB, exclusive above 40 (AC-51).
- Dependency direction: `mtplx_entry` imports catalog + discovery;
  `mtplx_packs` imports catalog + discovery + mtplx_entry; `catalog_synth`
  imports mtplx_entry. Nothing imports catalog_synth or app from these modules.

## Test-to-file mapping

* `tests/test_discovered_models_api.py::test_discover_post_flags_models_not_in_catalog`
    -> `src/vortex/app.py`
* `tests/test_discovered_models_api.py::test_get_lists_discovered_models`
    -> `src/vortex/app.py`
* `tests/test_discovered_models_api.py::test_wire_schema_carries_all_discovered_model_fields`
    -> `src/vortex/app.py`
* `tests/test_discovery_mtplx.py::test_a_pack_row_becomes_an_mtplx_discovered_model`
    -> `src/vortex/discovery.py`
* `tests/test_discovery_mtplx.py::test_without_the_pack_scan_discovery_is_unchanged`
    -> `src/vortex/discovery.py`
* `tests/test_discovery_mtplx.py::test_lm_studio_rows_come_first_then_packs`
    -> `src/vortex/discovery.py`
* `tests/test_discovery_mtplx.py::test_pack_is_in_catalog_when_an_entry_launches_its_repo_id`
    -> `src/vortex/discovery.py`
* `tests/test_discovery_mtplx.py::test_pack_is_in_catalog_when_an_entry_serves_its_folder`
    -> `src/vortex/discovery.py`
* `tests/test_discovery_mtplx.py::test_pack_is_in_catalog_when_an_entry_is_named_by_its_key`
    -> `src/vortex/discovery.py`
* `tests/test_discovery_mtplx.py::test_unrelated_entry_leaves_the_pack_new`
    -> `src/vortex/discovery.py`
* `tests/test_catalog_synth_mtplx.py::test_repo_id_is_the_folder_name_with_the_first_separator_as_a_slash`
    -> `src/vortex/mtplx_entry.py`
* `tests/test_catalog_synth_mtplx.py::test_mtplx_entry_builder_uses_the_given_binary_and_quant`
    -> `src/vortex/mtplx_entry.py`
* `tests/test_mtplx_packs.py::test_models_root_is_the_mtplx_cache`
    -> `src/vortex/mtplx_packs.py`
* `tests/test_mtplx_packs.py::test_a_pack_folder_becomes_a_row`
    -> `src/vortex/mtplx_packs.py`
* `tests/test_mtplx_packs.py::test_pack_size_counts_every_file_including_sub_folders`
    -> `src/vortex/mtplx_packs.py`
* `tests/test_mtplx_packs.py::test_rows_are_sorted_by_folder_name`
    -> `src/vortex/mtplx_packs.py`
* `tests/test_mtplx_packs.py::test_folders_that_are_not_complete_packs_are_skipped`
    -> `src/vortex/mtplx_packs.py`
* `tests/test_mtplx_packs.py::test_unreadable_config_lists_the_pack_without_an_architecture`
    -> `src/vortex/mtplx_packs.py`
* `tests/test_mtplx_packs.py::test_missing_models_root_yields_no_rows`
    -> `src/vortex/mtplx_packs.py`
* `tests/test_mtplx_packs.py::test_default_root_is_read_when_the_scan_runs`
    -> `src/vortex/mtplx_packs.py`
* `tests/test_mtplx_packs.py::test_discover_all_models_adds_the_pack_scan_to_discovery`
    -> `src/vortex/mtplx_packs.py`
* `tests/test_catalog_synth_mtplx.py::test_mtplx_pack_becomes_an_mtplx_quickstart_entry`
    -> `src/vortex/catalog_synth.py`
* `tests/test_catalog_synth_mtplx.py::test_mtplx_entry_is_exclusive_above_40_gib`
    -> `src/vortex/catalog_synth.py`
* `tests/test_catalog_synth_mtplx.py::test_pack_already_launched_by_repo_id_is_refused`
    -> `src/vortex/catalog_synth.py`
* `tests/test_catalog_synth_mtplx.py::test_pack_already_served_from_its_folder_is_refused`
    -> `src/vortex/catalog_synth.py`
* `tests/test_catalog_synth_mtplx.py::test_pack_without_an_architecture_is_refused`
    -> `src/vortex/catalog_synth.py`
* `tests/test_catalog_synth.py::test_port_range_and_binaries_are_the_ceo_policy`
    -> `src/vortex/catalog_synth.py`
* `tests/test_mtplx_app.py::test_adding_a_discovered_pack_creates_a_persisted_mtplx_entry`
    -> `src/vortex/catalog_synth.py`
* `tests/test_discovered_models_api.py::test_build_app_defaults_to_real_model_discovery`
    -> `src/vortex/app.py`

## Task DAG

Task order: T1 (discovery.py) -> T2 (mtplx_entry.py) -> T3 (mtplx_packs.py) -> T4 (catalog_synth.py) -> T5 (app.py)

`src/vortex/mtplx_entry.py` depends on `src/vortex/discovery.py`
`src/vortex/mtplx_packs.py` depends on `src/vortex/discovery.py`
`src/vortex/mtplx_packs.py` depends on `src/vortex/mtplx_entry.py`
`src/vortex/catalog_synth.py` depends on `src/vortex/mtplx_entry.py`
`src/vortex/app.py` depends on `src/vortex/mtplx_packs.py`

## Coder briefs (verbatim)

### T1 — src/vortex/discovery.py (pack rows in discover_models)

Add MTPLX pack rows to `discover_models` in `src/vortex/discovery.py`.

1. Add one new keyword parameter as the LAST parameter of `discover_models`:
   `mtplx: Callable[[], list[dict]] | None = None`. Every existing parameter
   keeps its name, default and position.
2. When `mtplx` is given, call it once. Each row it returns is a dict with
   exactly these keys: `key`, `display_name`, `publisher`, `architecture`,
   `size_bytes`, `path`, `repo_id`. For each row, in row order, append one
   `DiscoveredModel` to the result AFTER all LM Studio models, built with
   `key`, `display_name`, `publisher`, `architecture`, `size_bytes` and `path`
   copied from the row, `fmt="mtplx"`, `source="mtplx"`, and `in_catalog` as
   in step 3. Every other `DiscoveredModel` field keeps its default
   (`loaded` stays False).
3. A pack row's `in_catalog` is True when any catalog entry in
   `catalog_entries` matches it: the entry's `public_id` or `upstream_alias`
   equals the row's `key`; or the entry's `source_path` equals the row's
   `path`; or the entry's `launch_command` list contains the row's `path` or
   the row's `repo_id` as one of its items. Otherwise it is False.
4. When `mtplx` is None, `discover_models` returns exactly what it returns
   today.

The repo id arrives in the row, so this file keeps its current imports apart
from what `Callable` and the new code need from the standard library.

Self-verify: `discover_models(catalog_entries=[], fetch=lambda _u: [],
paths=dict)` returns `[]`; with `mtplx=lambda: [row]` it returns one model
whose `fmt` and `source` are both "mtplx"; ruff and mypy are clean.

### T2 — src/vortex/mtplx_entry.py (MTPLX catalog entry)

Create `src/vortex/mtplx_entry.py`, a small module with a module docstring and
two public functions. Imports: `Path` from `pathlib`, `CatalogEntry` from
`.catalog`, `DiscoveredModel` from `.discovery`.

1. `repo_id_for(path: str) -> str` — take the last folder name of `path`
   (ignore one trailing "/") and replace only its FIRST "--" with "/".
   Examples: ".../Youssofal--Inkling-2-Mini" -> "Youssofal/Inkling-2-Mini";
   "/m/Org--name--v2" -> "Org/name--v2".
2. `mtplx_entry(model: DiscoveredModel, public_id: str, port: int,
   binary: str, quant: str | None) -> CatalogEntry` — return
   `CatalogEntry.model_validate(...)` of a dict with:
   - `public_id`: public_id; `runtime`: "mtplx"; `engine`: "mtplx";
   - `launch_command`: the list [binary, "quickstart", "--model",
     repo_id_for(model.path), "--host", "127.0.0.1", "--port", str(port),
     "--model-id", public_id] (use "" for a missing model.path);
   - `port`: port; `ready_url`: "http://127.0.0.1:<port>/v1/models";
     `chat_endpoint`: "http://127.0.0.1:<port>/v1/chat/completions";
   - `upstream_alias`: public_id; `source_path`: model.path;
     `origin`: "local"; `display_name`: model.display_name; `quant`: quant;
     `extras`: ["MTP"];
   - `ram_estimate_gb`: model.size_bytes / 1024**3 rounded to 0.1, or None
     when size_bytes is 0 or None; `exclusive`: True exactly when that
     estimate exceeds 40.

Self-verify: `repo_id_for` gives the two examples above; for a 20 GiB model on
port 8250 the entry has `ram_estimate_gb` 20.0, `exclusive` False, and
"8250" right after "--port"; ruff and mypy are clean.

### T3 — src/vortex/mtplx_packs.py (MTPLX pack scan)

Create `src/vortex/mtplx_packs.py`: a module docstring, one constant and two
public functions. Imports: `json`, `Path` from `pathlib`, `CatalogEntry` from
`.catalog`, `DiscoveredModel` and `discover_models` from `.discovery`,
`repo_id_for` from `.mtplx_entry`.

1. `MTPLX_MODELS_ROOT = Path.home() / ".mtplx/models"`.
2. `mtplx_rows(models_root: Path | None = None) -> list[dict]` — scan
   `models_root`, or the module's `MTPLX_MODELS_ROOT` read at call time when
   None. Return one row per direct sub-folder that is a complete pack, sorted
   by folder name. A folder is a complete pack when its name contains "--"
   and its own files include `config.json`, `mtplx_runtime.json` and at least
   one name ending ".safetensors", and none of its own files ends
   ".incomplete". Plain files in the root are ignored. The row is a dict:
   `key` folder name lowercased; `publisher` the part before the first "--";
   `display_name` the part after it; `repo_id` `repo_id_for(str(folder))`;
   `path` `str(folder)`; `size_bytes` the summed size of every file in the
   folder and all its sub-folders; `architecture` the `model_type` value of
   `config.json`, or None when that file is not valid JSON or not a JSON
   object. A missing or unreadable root returns []; a folder that cannot be
   read is skipped.
3. `discover_all_models(catalog_entries: list[CatalogEntry] | None = None)
   -> list[DiscoveredModel]` — return the result of calling the module-level
   name `discover_models` with exactly two keyword arguments:
   `catalog_entries=catalog_entries` and `mtplx=mtplx_rows` (the function
   itself, uncalled).

Self-verify: a tmp folder "Youssofal--Inkling-2-Mini" holding config.json,
a .safetensors file and mtplx_runtime.json gives one row with key
"youssofal--inkling-2-mini"; a missing root gives []; ruff and mypy are clean.

### T4 — src/vortex/catalog_synth.py (MTPLX packs become entries)

Teach `synthesize_entry` in `src/vortex/catalog_synth.py` the "mtplx" format.

1. `RUNTIME_BINARIES` gains a third key: `"mtplx": "/opt/homebrew/bin/mtplx"`.
   The "mlx" and "gguf" keys and `PORT_RANGE` keep their values.
2. Add the import `from .mtplx_entry import mtplx_entry, repo_id_for`.
3. A model with `fmt == "mtplx"` is a supported format. For it,
   `synthesize_entry` keeps its existing refusals (no path, no architecture,
   already in the catalog) and its existing choice of public id and lowest
   free port, then returns `mtplx_entry(model, <that public id>, <that port>,
   <the binary its existing binary lookup gives for "mtplx">,
   model.quantization)`.
4. For an "mtplx" model, `synthesize_entry` raises its "already in the
   catalog as <id>" SynthesisError when any catalog entry has `source_path`
   equal to `model.path`, or a `launch_command` list containing
   `model.path` or `repo_id_for(model.path)` as one of its items.

Self-verify: an "mtplx" model of 20 GiB, against a catalog whose only entry
uses port 8200, gives an entry with `runtime` "mtplx" on port 8201; the same
model against an entry launching "Youssofal/Inkling-2-Mini-MTPLX-Optimized-
Quality" for a pack at ".../Youssofal--Inkling-2-Mini-MTPLX-Optimized-Quality"
raises SynthesisError mentioning "already"; ruff and mypy are clean.

### T5 — src/vortex/app.py (dashboard discovery includes MTPLX packs)

Make the dashboard's default model discovery include the MTPLX packs, in
`src/vortex/app.py`.

1. Add the import `from .mtplx_packs import discover_all_models`, placed
   directly above the existing `from .operations import OperationStore` line.
2. In the signature of `build_app`, the existing parameter `model_discovery`
   keeps its name and position; only its default value changes, to
   `discover_all_models`. Edit that one existing line in place.
3. After step 2, if `discover_models` is no longer used anywhere in app.py,
   remove that one name from its `from .discovery import ...` line, keeping
   the other names on that line.

Self-verify, all must hold in the finished file:
- `from .mtplx_packs import discover_all_models` is present;
- `build_app`'s signature has exactly ONE `model_discovery` parameter, and its
  default is `discover_all_models`;
- ruff and mypy are clean.
