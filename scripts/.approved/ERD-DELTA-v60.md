# ERD-DELTA v60 — llama.cpp launch, task ids (T15), planning-only

## Changed acceptance criteria

None. Planning-only repair: v59 numbered `src/vortex/catalog_synth.py` T2,
but the carried plan already holds it as T1, so the plan gate refused the
synthesized plan. The same two briefs, unchanged in content, under the
carried id for `catalog_synth.py` and a new id T2 for the new module.

## Superseded acceptance criteria

None.

## Changed files

None.

## Test-to-file mapping

None.

## Task DAG

Task order: T2 (gguf_launch.py) -> T1 (catalog_synth.py)

`src/vortex/catalog_synth.py` depends on `src/vortex/gguf_launch.py`

## Coder briefs (verbatim)

### T1 — src/vortex/catalog_synth.py (replaces)

1. Change the `binaries` parameter of `synthesize_entry` to `binaries: dict[str, str] | None = None`. At the top of the function, when it is None, use `{**RUNTIME_BINARIES, "gguf": llama_server_binary()}`. Leave `RUNTIME_BINARIES` itself unchanged.

2. In the GGUF branch, build the launch command as `gguf_launch_command(binaries["gguf"], path, port, alias=<the upstream alias this function already computes>, architecture=model.architecture, max_context=model.max_context)`, where `path` is the verified file this function already uses for `-m`. The runtime stays "llama-server" and the engine "llama.cpp". MLX and MTPLX branches stay exactly as they are.

3. The import block must be exactly this (keep a leading `from __future__ import annotations` line and its blank line if the file has one), with each name imported once:

    import os
    import re
    from pathlib import Path

    from .catalog import Catalog, CatalogEntry
    from .discovery import LMSTUDIO_MODELS_ROOT, DiscoveredModel
    from .gguf_launch import gguf_launch_command, llama_server_binary
    from .labels import describe
    from .mtplx_entry import mtplx_entry, repo_id_for

Self-check: `synthesize_entry(model, catalog)` for a GGUF model starts its launch command with `llama_server_binary()`, and passing `binaries=` still wins.

### T2 — src/vortex/gguf_launch.py (replaces)

Create `src/vortex/gguf_launch.py` with a one-line module docstring and exactly this import block:

    import json
    import logging
    from pathlib import Path

Then `log = logging.getLogger(__name__)` and these constants: `DEFAULT_LLAMA_SERVER = "/opt/homebrew/bin/llama-server"`, `RUNTIMES_FILE = Path(__file__).resolve().parents[2] / "config" / "runtimes.local.json"`, `MTP_ARCHITECTURES = frozenset({"qwen4exp"})`, `MAX_CONTEXT = 131072`. Set `__all__` to the four public names below.

`llama_server_binary(path: Path = RUNTIMES_FILE) -> str`: if `path` does not exist return `DEFAULT_LLAMA_SERVER`. Read it with `json.loads(path.read_text(encoding="utf-8"))`; on `OSError` or `ValueError` log a warning with `log.warning("... %s", exc)` and return the default. Return the "llama-server" value when the data is a dict and that value is a str for which `Path(value).is_absolute()`; otherwise log a warning and return the default.

`find_mmproj(model_file: str) -> str | None`: look in `Path(model_file).parent` and that folder's parent for files matching `mmproj*.gguf` (`is_file()`). Exactly one match: return it as str. None or several: return None.

`gguf_launch_command(binary: str, model_file: str, port: int, *, alias: str, architecture: str | None, max_context: int | None) -> list[str]`: start with `[binary, "-m", model_file, "--host", "127.0.0.1", "--port", str(port), "--alias", alias, "--jinja", "-ngl", "99"]`. Then append `["-c", str(min(max_context, MAX_CONTEXT))]` when `max_context` is truthy; `["--mmproj", found]` when `find_mmproj(model_file)` returns a path; `["--spec-type", "draft-mtp", "--spec-draft-n-max", "2"]` when `architecture in MTP_ARCHITECTURES`. Return the list.

Self-check: for a Qwen4 shard with one `mmproj-F16.gguf` one folder up and max context 1048576, the command holds `-c 131072`, `--mmproj` and `draft-mtp`.
