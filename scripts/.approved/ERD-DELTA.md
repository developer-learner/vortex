# ERD-DELTA v73 — AC-105: last HTTP error & 504 on read timeout

## Changed acceptance criteria

- AC-108:
  1. If every candidate fails and any returned a non-200 HTTP error, return the last such HTTP status and body (with its content-type), after trying all other candidates. Return 502 only when all candidates failed with transport/connection errors.
  2. Do not try another model after `httpx.ReadTimeout`: return HTTP 504 immediately (both streaming and non-streaming). Still move on to the next candidate for other `httpx.RequestError` (e.g. `ConnectError`) and non-200 HTTP replies.

## Superseded acceptance criteria

- AC-105 (replaced by AC-108).

## Changed files

- `src/vortex/app.py` — EDIT: update `model == "auto"` error/retry handling in `chat_completions`.

## Standing invariants these files carry (restated, unchanged)

- Never log request prompts or message bodies.
- Never load or unload models during `POST /v1/chat/completions`.
- Exact model IDs and `X-Vortex-Model-Identity` behavior remain unchanged.

## Test-to-file mapping

* `tests/test_auto_model.py::test_auto_picks_single_loaded_model_non_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_picks_single_loaded_model_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_picks_randomly_among_several_loaded_models`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_returns_503_when_no_models_loaded_and_never_loads`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_retries_next_model_on_error_non_streaming`
    -> `src/vortex/app.py`
* `tests/test_auto_model.py::test_auto_retries_next_model_on_error_streaming`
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
* `tests/test_auto_model.py::test_exact_id_and_identity_unchanged_alongside_auto`
    -> `src/vortex/app.py`

## Task DAG

Task order: T1 (app.py)

## Coder briefs (verbatim)

### T1 — src/vortex/app.py (update model="auto" error handling for AC-105)

In `src/vortex/app.py`, inside `chat_completions` for the `model == "auto"` branch:

1. Keep the existing `httpx.AsyncClient` lifecycle: each candidate creates its own `client = httpx.AsyncClient(timeout=httpx.Timeout(300.0))` and closes it in `passthrough()`'s `finally:` on streaming 200, or immediately on error/non-200/non-streaming completion.
2. Catch `httpx.ReadTimeout` BEFORE `httpx.RequestError` in both the streaming and non-streaming branches of `_try_candidate`:
   - Close `client` and immediately `raise HTTPException(status_code=504, detail=f"upstream read timeout: {exc}") from exc` so no further candidates are tried.
   - Other `httpx.RequestError` exceptions (e.g. `ConnectError`) still return `None` so the loop tries the next candidate.
3. Track the last non-200 HTTP response across candidates (`last_http_error: Response | None = None`, or `(status_code, content, media_type)`):
   - When a candidate returns `upstream.status_code != 200` (both streaming and non-streaming), read/close `upstream` and `client`, record `(upstream.status_code, upstream.content, upstream.headers.get("content-type", "application/json"))` as the latest HTTP error, and continue trying the remaining candidates.
   - If the candidate loop finishes without any 200 response:
     - If an HTTP error was recorded, return `Response(content=last_content, status_code=last_status, media_type=last_media)`.
     - Otherwise (all candidates failed with transport/connection errors), `raise HTTPException(status_code=502, detail="all loaded models failed")`.

Self-verify: all tests in `tests/test_auto_model.py` and `tests/test_client_identity.py` pass; `ruff` and `mypy` are clean.
