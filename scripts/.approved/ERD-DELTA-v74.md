# ERD-DELTA v74 — AC-109: connection cleanup, error-body read handling, active-op filter, clean typing

## Changed acceptance criteria

- AC-109 (refines AC-103 and AC-108):
  1. Non-streaming `model="auto"` closes `httpx.AsyncClient` on every outcome (200, non-200, `ReadTimeout`, `RequestError`).
  2. Streaming non-200 `upstream.aread()` wraps the read in `try/except/finally`: always closes both `upstream` and `client`; on `httpx.ReadTimeout` raises HTTP 504 immediately without trying another model; on any other `httpx.RequestError` (e.g. cut-off reply / `RemoteProtocolError`) returns `None` so the loop tries the next candidate.
  3. `_try_candidate` return type is `Response | tuple[int, bytes, str] | None` with no `# type: ignore` comments.
  4. `model="auto"` excludes models with an active operation (`ops.active_for(e.public_id) is None`).
  5. Exact-model path (`model != "auto"`) is NOT modified.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/app.py` — EDIT: fix `model == "auto"` branch in `chat_completions` only.

## Standing invariants these files carry (restated, unchanged)

- Never log request prompts or message bodies.
- Never load or unload models during `POST /v1/chat/completions`.
- Exact model IDs and `X-Vortex-Model-Identity` behavior remain untouched.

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

### T1 — src/vortex/app.py (fix auto-model cleanup, error-body read, active-op filter, typing)

In `src/vortex/app.py`, edit ONLY the `if model == "auto":` block inside `chat_completions`. Leave the exact-model path (`model != "auto"`) untouched.

1. Exclude models with an active operation:
   `candidates = [e for e in manager.client_ready() if ops.active_for(e.public_id) is None]`
   If `not candidates`, `raise HTTPException(status_code=503, detail="no_model_loaded")`.
2. Change `_try_candidate`'s return annotation to `-> Response | tuple[int, bytes, str] | None` and remove all `# type: ignore[return-value]` comments.
3. In `if stream_flag:` of `_try_candidate`:
   - Create `client = httpx.AsyncClient(timeout=httpx.Timeout(300.0))` inside `if stream_flag:`.
   - On `client.send(upstream_request, stream=True)` raising `httpx.ReadTimeout as exc`, close `client` and `raise HTTPException(status_code=504, detail=f"upstream read timeout: {exc}") from exc`; on any other `httpx.RequestError`, close `client` and `return None`.
   - When `upstream.status_code != 200`, wrap `await upstream.aread()` in `try/except/finally`: in `finally`, always `await upstream.aclose()` and `await client.aclose()`; on `httpx.ReadTimeout as exc`, `raise HTTPException(status_code=504, detail=f"upstream read timeout: {exc}") from exc`; on any other `httpx.RequestError`, `return None`; otherwise return `(upstream.status_code, upstream.content, upstream.headers.get("content-type", "application/json"))`.
   - On 200, keep `history.used(entry.public_id)` and `StreamingResponse(passthrough(), ...)` closing both `upstream` and `client` in `passthrough`'s `finally:`.
4. In `else:` (non-streaming) of `_try_candidate`:
   - Use `async with httpx.AsyncClient(timeout=httpx.Timeout(300.0)) as client:` around `await client.post(...)` so `client` is always closed on 200, non-200, `ReadTimeout`, and `RequestError`.
   - Inside that block, catch `httpx.ReadTimeout as exc` -> `raise HTTPException(status_code=504, detail=f"upstream read timeout: {exc}") from exc`, and other `httpx.RequestError` -> `return None`.
   - After `async with`, keep existing non-200 tuple return and 200 `history.used` + JSON `"model"` rewrite + `X-Vortex-Model` header.

Self-verify: `tests/test_auto_model.py`, `tests/test_client_identity.py`, `ruff check src/`, and `mypy --explicit-package-bases src/` all pass with zero `# type: ignore` in `chat_completions`.
