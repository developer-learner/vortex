# ERD-DELTA v79 — correct app.py after v76, answers.py is finished

## Changed acceptance criteria

- AC-115: the 400 replies stay as they were; a streamed answer records usage (app).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/app.py` — EDIT: four small corrections in `chat_completions`.

`src/vortex/answers.py` is finished and passed its tests in v76. It is in
`no_edit_files`: it is checked again, not written again.

Repair diagnosis for `src/vortex/app.py`: three mapped tests fail because the streaming branch lost its `history.used` call and the non-streaming read timeout still raises HTTPException, and both 400 replies changed shape | no other module is at fault: `src/vortex/answers.py` passes all its tests and `failure` and `clean_answer` are called correctly | tests/test_answers_api.py and tests/test_auto_model.py pass after the four edits in the brief

Repair strategy for `src/vortex/app.py`: do not write the feature again; keep the landed file and apply only the four literal replacements in the brief, each anchored on one existing line

## Test-to-file mapping

* `tests/test_answers_api.py::test_auto_takes_the_thinking_out_of_the_answer`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_auto_asks_the_next_model_when_one_gives_no_answer`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_auto_says_so_when_no_model_gives_an_answer`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_auto_does_not_ask_again_when_the_length_limit_left_no_answer`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_a_refusal_with_a_status_is_told_before_a_missing_answer`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_nothing_loaded_has_the_common_shape`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_a_model_that_drops_every_connection_has_the_common_shape`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_a_slow_model_has_the_common_shape`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_a_named_model_that_is_not_loaded_is_never_replaced`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_a_named_model_that_changed_has_the_common_shape`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_a_named_model_that_fails_midway_is_reported_and_closed`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_a_named_models_own_reply_is_passed_on_untouched`
    -> `src/vortex/app.py`
* `tests/test_answers_api.py::test_a_malformed_request_keeps_its_own_error`
    -> `src/vortex/app.py`

## Task DAG

Task order: T1 (app.py)

## Coder briefs (verbatim)

### T1 — src/vortex/app.py (replaces)

`src/vortex/app.py` already uses `clean_answer` and `failure`. Make only these
four edits in `chat_completions`; change nothing else.

1. In `_try_candidate`, streaming branch: directly before
   `async def passthrough() -> AsyncIterator[bytes]:`, after the
   `if upstream.status_code != 200:` block, add the line
   `history.used(entry.public_id)`. Keep the other `history.used` calls.
2. In `_try_candidate`, non-streaming branch, replace
```python
                        except httpx.ReadTimeout as exc:
                            raise HTTPException(status_code=504, detail=f"upstream read timeout: {exc}") from exc
```
   with
```python
                        except httpx.ReadTimeout:
                            return failure(504, "model_too_slow", "The model took too long to answer.", "upstream read timeout")
```
3. Replace `return failure(400, "invalid_request", "Invalid JSON body.", "invalid JSON body")` with
```python
            return JSONResponse(
                status_code=400,
                content={"error": {"message": "invalid JSON body",
                                   "type": "invalid_request_error"}},
            )
```
4. Replace `return failure(400, "invalid_request", "Body must be a JSON object.", "body must be a JSON object")` with
```python
            return JSONResponse(
                status_code=400,
                content={"error": {"message": "body must be a JSON object",
                                   "type": "invalid_request_error"}},
            )
```
Self-verify: `chat_completions` holds no `raise HTTPException`; ruff and mypy
are clean.
