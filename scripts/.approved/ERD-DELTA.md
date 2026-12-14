# ERD-DELTA v58 — verified GGUF repair (T14), planning-only

## Changed acceptance criteria

None. Planning-only repair: the v57 brief named the new imports but not the
sorted import block, and the coder failed ruff I001 three times (and once
imported `Path` twice). This brief states the exact block.

## Superseded acceptance criteria

None.

## Changed files

None.

## Test-to-file mapping

None.

## Coder briefs (verbatim)

### T1 — src/vortex/catalog_synth.py (replaces)

Give `synthesize_entry` a new keyword parameter `models_root: Path = LMSTUDIO_MODELS_ROOT`, after `binaries`.

The module's import block must be exactly this, in this order, with one blank line between the two groups and `Path` imported only once (keep a leading `from __future__ import annotations` line and its blank line if the file has one):

    import os
    import re
    from pathlib import Path

    from .catalog import Catalog, CatalogEntry
    from .discovery import LMSTUDIO_MODELS_ROOT, DiscoveredModel
    from .labels import describe
    from .mtplx_entry import mtplx_entry, repo_id_for

Add a helper `_resolve_gguf(reported: str, models_root: Path) -> str` that returns the file path to use or raises `SynthesisError`:
1. If `Path(reported).is_file()`, return `reported` unchanged.
2. If `Path(reported)` is inside `models_root` (use `Path(reported).is_relative_to(models_root)`), let `rel` be the path relative to `models_root` and collect `sorted(p for p in models_root.glob("*/" + str(rel)) if p.is_file())`. Exactly one match: return `str(match)`. Two or more: raise `SynthesisError("ambiguous model file " + str(rel) + ": " + str(count) + " folders hold it")`.
3. Otherwise raise `SynthesisError("model file not found: " + reported)`.

In `synthesize_entry`, keep the existing order of checks. Right after the architecture check, when `model.fmt == "gguf"`, set the path to `_resolve_gguf(model.path, models_root)`; for every other format the path stays `model.path`. Use that path everywhere after this point: the "already in the catalog" comparison with entries' `source_path` and `launch_command`, the `-m` argument, `upstream_alias`, and `source_path`.

MLX and MTPLX synthesis stay exactly as they are.

Self-check: a GGUF model whose reported file is missing but exists once under `models_root/<one folder>/` gets an entry whose `-m` and `source_path` are that existing file.
