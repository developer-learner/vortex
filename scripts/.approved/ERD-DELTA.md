# ERD-DELTA v61 — one copy of each launch flag (T15 follow-up)

## Changed acceptance criteria

AC-79: the synthesized GGUF launch command equals `gguf_launch_command(...)`
exactly; no flag repeats.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/catalog_synth.py` — EDIT: drop the host/port items still
  appended after the GGUF launch command.

## Test-to-file mapping

* `tests/test_gguf_launch.py::test_synthesized_qwen4_entry_uses_the_given_binary_and_features` -> `src/vortex/catalog_synth.py`
* `tests/test_gguf_launch.py::test_add_uses_the_configured_binary_by_default` -> `src/vortex/catalog_synth.py`

## Task DAG

Task order: T1 (catalog_synth.py)

## Coder briefs (verbatim)

### T1 — src/vortex/catalog_synth.py (one copy of each flag)

In the GGUF branch of `synthesize_entry`, the launch command must be exactly the list returned by `gguf_launch_command(...)`. Today the items `"--host", "127.0.0.1", "--port", str(port)` are still added after that list, so they appear twice. Remove that trailing addition for GGUF only; `gguf_launch_command` already includes host and port. The MLX and MTPLX launch commands stay exactly as they are. Change nothing else, including the import block.

Self-check: for a GGUF model, `launch_command.count("--port") == 1` and `launch_command.count("--host") == 1`.
