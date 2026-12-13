# ERD-DELTA v57 — verified GGUF file on Add (T14)

## Changed acceptance criteria

AC-72: GGUF synthesis uses the reported file when it exists, else the single
existing file at the same relative path one folder deeper under the LM Studio
models root. AC-73: no file or several files raise SynthesisError ("not found"
/ "ambiguous"), which the existing Add and Add all new routes already report
as 422 and as a skipped model (AC-32, AC-33).

## Superseded acceptance criteria

AC-28 is refined, not retired: its `-m <path>` is now the verified file. Two
frozen tests used made-up GGUF paths and are restaged with real files:
`tests/test_catalog_synth.py::test_gguf_model_becomes_a_llama_server_entry`
(tmp file, `models_root=tmp_path`) and the `beta-gguf` row of
`tests/test_catalog_add_api.py`, which now points at the empty fixture
`tests/fixtures/pub/Beta/Beta-Q4_K_M.gguf`.

## Changed files

- `src/vortex/catalog_synth.py` — EDIT: `synthesize_entry` gains
  `models_root` and resolves and verifies GGUF files.

The routes in `src/vortex/catalog_routes.py` need no change: they already
turn SynthesisError into 422 (Add) and a skipped row (Add all new), and they
call `synthesize_entry(model, catalog)`, so they get the default models root.
`lmstudio_model_paths` in `src/vortex/discovery.py` is unchanged: it still
joins the reported path onto the models root.

## Test-to-file mapping

* `tests/test_gguf_resolution.py::test_reported_path_without_its_folder_resolves_to_the_real_shard` -> `src/vortex/catalog_synth.py`
* `tests/test_gguf_resolution.py::test_an_existing_reported_file_is_used_as_is` -> `src/vortex/catalog_synth.py`
* `tests/test_gguf_resolution.py::test_a_missing_gguf_is_refused` -> `src/vortex/catalog_synth.py`
* `tests/test_gguf_resolution.py::test_an_ambiguous_gguf_is_refused` -> `src/vortex/catalog_synth.py`
* `tests/test_gguf_resolution.py::test_a_resolved_file_already_served_is_refused` -> `src/vortex/catalog_synth.py`
* `tests/test_gguf_resolution.py::test_add_reports_a_missing_gguf_and_saves_nothing` -> `src/vortex/catalog_synth.py`
* `tests/test_gguf_resolution.py::test_add_all_new_skips_a_missing_gguf_with_its_reason` -> `src/vortex/catalog_synth.py`
* `tests/test_catalog_synth.py::test_gguf_model_becomes_a_llama_server_entry` -> `src/vortex/catalog_synth.py`
* `tests/test_catalog_add_api.py::test_add_new_adds_every_synthesizable_new_model_on_distinct_ports` -> `src/vortex/catalog_synth.py`
* `tests/test_catalog_synth.py::test_unsynthesizable_models_raise_with_a_reason` -> `src/vortex/catalog_synth.py`

## Task DAG

Task order: T1 (catalog_synth.py)

## Coder briefs (verbatim)

### T1 — src/vortex/catalog_synth.py (verify GGUF file)

Give `synthesize_entry` a new keyword parameter `models_root: Path = LMSTUDIO_MODELS_ROOT`, after `binaries`. Import `LMSTUDIO_MODELS_ROOT` from `.discovery` on the existing `from .discovery import ...` line, and `from pathlib import Path`.

Add a helper `_resolve_gguf(reported: str, models_root: Path) -> str` that returns the file path to use or raises `SynthesisError`:
1. If `Path(reported).is_file()`, return `reported` unchanged.
2. If `Path(reported)` is inside `models_root` (use `Path(reported).is_relative_to(models_root)`), let `rel` be the path relative to `models_root` and collect `sorted(p for p in models_root.glob("*/" + str(rel)) if p.is_file())`. Exactly one match: return `str(match)`. Two or more: raise `SynthesisError("ambiguous model file " + str(rel) + ": " + str(count) + " folders hold it")`.
3. Otherwise raise `SynthesisError("model file not found: " + reported)`.

In `synthesize_entry`, keep the existing order of checks. Right after the architecture check, when `model.fmt == "gguf"`, set the path to `_resolve_gguf(model.path, models_root)`; for every other format the path stays `model.path`. Use that path everywhere after this point: the "already in the catalog" comparison with entries' `source_path` and `launch_command`, the `-m` argument, `upstream_alias`, and `source_path`.

MLX and MTPLX synthesis stay exactly as they are.

Self-check: a GGUF model whose reported file is missing but exists once under `models_root/<one folder>/` gets an entry whose `-m` and `source_path` are that existing file.
