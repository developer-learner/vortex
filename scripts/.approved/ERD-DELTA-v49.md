# ERD-DELTA v49 — MTPLX packs in Discovered models and Add

v49 makes an MTPLX pack (`~/.mtplx/models/<Owner>--<Name>/`) a discovered model
and lets Add turn it into an `mtplx quickstart` catalog entry. Two small NEW
modules own the new knowledge (the pack scan; the entry shape) so the edits to
the existing files stay small and anchored. Every file carries a verbatim
brief; the plan is synthesized mechanically.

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

Two edits in `src/vortex/discovery.py`; change nothing else.

1. In the signature of `discover_models`, replace the line
       paths: Callable[[], dict[str, str]] | None = None,
   with these two lines:
       paths: Callable[[], dict[str, str]] | None = None,
       mtplx: Callable[[], list[dict]] | None = None,

2. At the end of `discover_models`, replace its last four lines
                       path=model_path,
                   )
               )
       return found
   with (keep the first three lines; the new loop sits at 4-space indent):
                       path=model_path,
                   )
               )
       for row in mtplx() if mtplx is not None else []:
           path = row["path"]
           in_catalog = (row["key"] in aliases or path in source_paths
                         or path in launch_cmds or row["repo_id"] in launch_cmds)
           found.append(
               DiscoveredModel(
                   key=row["key"], display_name=row["display_name"], publisher=row["publisher"],
                   architecture=row["architecture"], size_bytes=row["size_bytes"],
                   fmt="mtplx", source="mtplx", in_catalog=in_catalog, path=path,
               )
           )
       return found

`aliases`, `source_paths`, `launch_cmds` and `found` already exist in that
function. Self-verify: ruff and mypy clean; `discover_models(catalog_entries=[],
fetch=lambda _u: [], paths=dict)` still returns `[]`.

### T2 — src/vortex/mtplx_entry.py (MTPLX catalog entry)

Create the new file with exactly this content:

    """Catalog entry for an MTPLX pack, served by `mtplx quickstart`."""

    from __future__ import annotations

    from pathlib import Path

    from .catalog import CatalogEntry
    from .discovery import DiscoveredModel


    def repo_id_for(path: str) -> str:
        """`/models/Owner--Name` -> `Owner/Name`, the id `mtplx quickstart --model` takes."""
        return Path(path.rstrip("/")).name.replace("--", "/", 1)


    def mtplx_entry(model: DiscoveredModel, public_id: str, port: int, binary: str,
                    quant: str | None) -> CatalogEntry:
        path = model.path or ""
        ram = round(model.size_bytes / 2**30, 1) if model.size_bytes else None
        base = f"http://127.0.0.1:{port}/v1"
        return CatalogEntry.model_validate({
            "public_id": public_id, "runtime": "mtplx", "engine": "mtplx",
            "launch_command": [binary, "quickstart", "--model", repo_id_for(path),
                               "--host", "127.0.0.1", "--port", str(port),
                               "--model-id", public_id],
            "port": port, "ready_url": f"{base}/models",
            "chat_endpoint": f"{base}/chat/completions",
            "upstream_alias": public_id, "ram_estimate_gb": ram,
            "exclusive": ram is not None and ram > 40, "source_path": path,
            "origin": "local", "display_name": model.display_name, "quant": quant,
            "extras": ["MTP"]})

Self-verify: ruff and mypy clean.

### T3 — src/vortex/mtplx_packs.py (MTPLX pack scan)

Create the new file with exactly this content:

    """MTPLX model packs on disk: ~/.mtplx/models/<Owner>--<Name>/."""

    from __future__ import annotations

    import json
    from pathlib import Path

    from .catalog import CatalogEntry
    from .discovery import DiscoveredModel, discover_models
    from .mtplx_entry import repo_id_for

    MTPLX_MODELS_ROOT = Path.home() / ".mtplx/models"


    def _read_config(folder: Path) -> dict:
        try:
            config = json.loads((folder / "config.json").read_text())
        except (OSError, ValueError):
            return {}
        return config if isinstance(config, dict) else {}


    def _pack_row(folder: Path) -> dict | None:
        try:
            names = [f.name for f in folder.iterdir() if f.is_file()]
            size = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())
        except OSError:
            return None
        if "--" not in folder.name or "config.json" not in names:
            return None
        if "mtplx_runtime.json" not in names or not any(n.endswith(".safetensors") for n in names):
            return None
        if any(n.endswith(".incomplete") for n in names):
            return None
        owner, name = folder.name.split("--", 1)
        return {"key": folder.name.lower(), "display_name": name, "publisher": owner,
                "architecture": _read_config(folder).get("model_type"), "size_bytes": size,
                "path": str(folder), "repo_id": repo_id_for(str(folder))}


    def mtplx_rows(models_root: Path | None = None) -> list[dict]:
        """One row per complete pack folder, sorted by folder name; [] when unreadable."""
        root = models_root or MTPLX_MODELS_ROOT
        try:
            folders = sorted(d for d in root.iterdir() if d.is_dir())
        except OSError:
            return []
        return [r for r in map(_pack_row, folders) if r is not None]


    def discover_all_models(catalog_entries: list[CatalogEntry] | None = None) -> list[DiscoveredModel]:
        """LM Studio discovery plus the MTPLX packs on disk."""
        return discover_models(catalog_entries=catalog_entries, mtplx=mtplx_rows)

Self-verify: ruff and mypy clean.

### T4 — src/vortex/catalog_synth.py (MTPLX packs become entries)

Three edits in `src/vortex/catalog_synth.py`; change nothing else.

1. Replace these lines
       from .labels import describe

       PORT_RANGE = range(8200, 8300)
       RUNTIME_BINARIES = {"mlx": "/opt/homebrew/bin/mlx-serve",
                           "gguf": "/opt/homebrew/bin/llama-server"}
   with
       from .labels import describe
       from .mtplx_entry import mtplx_entry, repo_id_for

       PORT_RANGE = range(8200, 8300)
       RUNTIME_BINARIES = {"mlx": "/opt/homebrew/bin/mlx-serve",
                           "gguf": "/opt/homebrew/bin/llama-server",
                           "mtplx": "/opt/homebrew/bin/mtplx"}

2. Inside the `for e in catalog.entries:` loop, replace the line
           if e.public_id == pid or e.source_path == path or path in e.launch_command:
   with
           launched = path in e.launch_command or (
               fmt == "mtplx" and repo_id_for(path) in e.launch_command)
           if e.public_id == pid or e.source_path == path or launched:

3. Replace the line
       labels = describe(path, fmt, model.quantization, model.architecture)
   with these three lines (4-space indent):
       labels = describe(path, fmt, model.quantization, model.architecture)
       if fmt == "mtplx":
           return mtplx_entry(model, pid, port, binaries["mtplx"], labels.quant)

Self-verify: ruff and mypy clean.

### T5 — src/vortex/app.py (dashboard discovery includes MTPLX packs)

Three one-line edits in `src/vortex/app.py`; change nothing else.

1. Replace the line
       from .discovery import DiscoveredModel, Wrapper, discover_models, discover_wrappers
   with
       from .discovery import DiscoveredModel, Wrapper, discover_wrappers

2. Replace the line
       from .operations import OperationStore
   with these two lines:
       from .mtplx_packs import discover_all_models
       from .operations import OperationStore

3. In the signature of `build_app`, replace the line
       model_discovery=discover_models,
   with
       model_discovery=discover_all_models,

Self-verify: ruff and mypy clean; `discover_models` no longer appears in app.py.

