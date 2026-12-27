# ERD-DELTA v75 — AC-110: skip dropped (in_memory=False) models in model="auto"

## Changed acceptance criteria

- AC-110 (refines AC-103): `model="auto"` skips models whose `residency.view(entry, occupant)` is `False`, keeps models whose `residency.view` is `True` or `None`, and returns HTTP 503 `detail="no_model_loaded"` if none remain. Exact-model requests remain unchanged (AC-93).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/app.py` — EDIT: filter out `in_memory is False` in the `model == "auto"` branch of `chat_completions`.

## Standing invariants these files carry (restated, unchanged)

- Never log request prompts or message bodies.
- Never load or unload models during `POST /v1/chat/completions`.
- Exact model IDs (including dropped models, AC-93) and `X-Vortex-Model-Identity` behavior remain untouched.

## Test-to-file mapping

* `tests/test_auto_model.py::test_auto_picks_single_loaded_model_non_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_picks_single_loaded_model_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_picks_randomly_among_several_loaded_models`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_returns_503_when_no_models_loaded_and_never_loads`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_skips_models_with_active_operation`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_skips_dropped_model_and_picks_in_memory_model`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_returns_503_when_only_dropped_models_are_loaded`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_keeps_models_with_null_in_memory`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_retries_next_model_on_error_non_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_retries_next_model_on_error_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_retries_after_cutoff_error_reply_streaming_and_non_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_returns_502_when_all_loaded_models_fail`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_returns_last_http_error_when_all_candidates_fail_non_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_returns_last_http_error_when_all_candidates_fail_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_returns_504_on_read_timeout_without_retrying_non_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_returns_504_on_read_timeout_without_retrying_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_returns_504_on_read_timeout_reading_streaming_error_body`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_exact_id_and_identity_unchanged_alongside_auto`
    -> `src/vortex/app.py`

## Task DAG

Task order: T1 (app.py)

## Coder briefs (verbatim)

### T1 — src/vortex/app.py (skip dropped models in model="auto")

In `src/vortex/app.py`, edit ONLY the candidate selection at the start of `if model == "auto":` inside `chat_completions`. Leave the exact-model path (`model != "auto"`) untouched.

Replace:
```python
            candidates = [e for e in manager.client_ready() if ops.active_for(e.public_id) is None]
```
with:
```python
            ready = [e for e in manager.client_ready() if ops.active_for(e.public_id) is None]
            if ready:
                occupants = manager.occupants()
                candidates = [
                    e
                    for e in ready
                    if residency.view(e, occupants.get(e.public_id, SCAN_UNKNOWN)) is not False
                ]
            else:
                candidates = []
```
Keep `if not candidates: raise HTTPException(status_code=503, detail="no_model_loaded")` and everything else in `src/vortex/app.py` unchanged. (`residency` and `SCAN_UNKNOWN` are already in scope.)

Self-verify: `tests/test_auto_model.py`, `tests/test_residency_api.py`, `tests/test_client_identity.py`, `ruff check src/`, and `mypy --explicit-package-bases src/` all pass.
