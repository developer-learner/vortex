# ERD-DELTA v72 — model="auto" routing in chat completions

## Changed acceptance criteria

- AC-103: `model="auto"` picks at random from `manager.client_ready()` without loading or unloading.
- AC-104: `model="auto"` with no loaded, verified models returns 503 `detail="no_model_loaded"`.
- AC-105: `model="auto"` retries another loaded model on `httpx.RequestError` or non-200 status before answering starts, returning 502 if all fail.
- AC-106: `model="auto"` returns `X-Vortex-Model: <public_id>` header on streaming and non-streaming 200 responses, sets `"model": <public_id>` in non-streaming JSON responses, and calls `history.used(entry.public_id)`.
- AC-107: Exact model IDs and `X-Vortex-Model-Identity` work identically to v71.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/app.py` — EDIT: `chat_completions` handles `model == "auto"`.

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
* `tests/test_auto_model.py::test_exact_id_and_identity_unchanged_alongside_auto`
    -> `src/vortex/app.py`

## Task DAG

Task order: T1 (app.py)

## Coder briefs (verbatim)

### T1 — src/vortex/app.py (add model="auto" routing)

In `src/vortex/app.py`:
1. Import `random` from stdlib.
2. In `chat_completions`, after parsing `body` and reading `model = body.get("model")`:
   - If `model != "auto"`, keep the exact existing behavior (catalog lookup, `entry_state` check -> 404, `X-Vortex-Model-Identity` check -> 409, forwarding, streaming/non-streaming response, `history.used`).
   - If `model == "auto"`:
     - Read `candidates = list(manager.client_ready())`. Never call `manager.load` or `manager.unload`.
     - If `not candidates`: `raise HTTPException(status_code=503, detail="no_model_loaded")`.
     - Shuffle `candidates` in place with `random.shuffle(candidates)`.
     - Try each `entry` in `candidates` in order with `forwarded = {**body, "model": entry.upstream_alias or entry.public_id}` (never log `body` or prompts):
       - For `stream`: open stream via `client.send(client.build_request("POST", entry.chat_endpoint, json=forwarded), stream=True)`. On `httpx.RequestError`, close `client` and continue to the next candidate. On `upstream.status_code != 200`, read and close `upstream` and `client`, then continue to the next candidate. On 200, call `history.used(entry.public_id)` and return `StreamingResponse` with `headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "X-Vortex-Model": entry.public_id}`.
       - For non-streaming: `client.post(entry.chat_endpoint, json=forwarded, headers={"Content-Type": "application/json"})`. On `httpx.RequestError` or `upstream.status_code != 200`, continue to the next candidate. On 200, call `history.used(entry.public_id)`, parse `upstream.content` as JSON and if it is a `dict` set `"model"` to `entry.public_id` and re-encode as UTF-8 JSON, and return `Response(..., status_code=200, media_type=upstream.headers.get("content-type", "application/json"), headers={"X-Vortex-Model": entry.public_id})`.
     - If all candidates fail before answering starts, `raise HTTPException(status_code=502, detail="all loaded models failed")` (or include the last transport error detail).

Self-verify: all tests in `tests/test_auto_model.py` and `tests/test_client_identity.py` pass; `ruff` and `mypy` are clean.
