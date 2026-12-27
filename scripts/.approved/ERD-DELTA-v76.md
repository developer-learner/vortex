# ERD-DELTA v76 — clean answers and clear failures

## Changed acceptance criteria

- AC-111: thinking blocks leave the content of an automatic answer (answers, app).
- AC-112: an empty reply is no answer (answers, app).
- AC-113: one shape for the failures Vortex reports (answers, app).
- AC-114: a named model is never replaced; its failures have the same shape (app).

## Superseded acceptance criteria

None. AC-114 refines AC-107: statuses and `detail` texts stay as they were.

## Changed files

- `src/vortex/answers.py` — NEW: `clean_answer`, `failure`.
- `src/vortex/app.py` — EDIT: use them in `chat_completions`.

## Standing invariants these files carry (restated, unchanged)

- Never log request prompts or message bodies.
- Never load or unload models during `POST /v1/chat/completions`.
- Every `httpx.AsyncClient` and response is closed on every outcome.
- The last upstream HTTP error is returned with its own status and body (AC-108).

## Test-to-file mapping

* `tests/test_answers.py::test_thinking_is_taken_out_of_the_answer`
    -> `src/vortex/answers.py`
* `tests/test_answers.py::test_an_ordinary_answer_is_not_changed`
    -> `src/vortex/answers.py`
* `tests/test_answers.py::test_an_answer_with_separate_thinking_is_not_changed`
    -> `src/vortex/answers.py`
* `tests/test_answers.py::test_no_answer_is_reported_with_its_cause`
    -> `src/vortex/answers.py`
* `tests/test_answers.py::test_a_reply_without_a_message_is_blank`
    -> `src/vortex/answers.py`
* `tests/test_answers.py::test_a_tool_call_a_refusal_and_parts_are_answers`
    -> `src/vortex/answers.py`
* `tests/test_answers.py::test_one_good_choice_is_enough_and_every_choice_is_cleaned`
    -> `src/vortex/answers.py`
* `tests/test_answers.py::test_a_failure_has_one_shape`
    -> `src/vortex/answers.py`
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

## Task DAG

Task order: T1 (answers.py) -> T2 (app.py)

`src/vortex/app.py` depends on `src/vortex/answers.py`

## Coder briefs (verbatim)

### T1 — src/vortex/answers.py (clean answer, failure shape)

Create `src/vortex/answers.py` with a one-line module docstring. Imports:
`from __future__ import annotations`, then `import re`, then
`from fastapi.responses import JSONResponse`.

1. Module constant `_LONE_END = re.compile(r"^[ \t]*</think>[ \t]*$", re.MULTILINE)`.
2. `_without_thinking(text: str) -> str`. When `text.lstrip()` starts with
   "<think>", return `text.partition("</think>")[2].lstrip()` (this is "" when
   the block never ends). Otherwise search `_LONE_END` in `text`; when nothing
   is found, or "<think>" occurs in `text` before the match, return `text`
   unchanged. Otherwise return the text after the match, with `.lstrip()`.
3. `clean_answer(data: dict[str, object]) -> str | None` changes `data` in place
   and returns None when it holds an answer, else "cut_off" or "blank".
   - `data.get("choices")` counts only when it is a list; skip an item that is
     not a dict. Remember whether any choice has "finish_reason" equal to
     "length", also when its message is missing.
   - A choice's "message" counts only when it is a dict. When its "content" is a
     str and neither message.get("reasoning_content") nor
     message.get("reasoning") is truthy, store `_without_thinking(content)` back
     as "content". Go through every choice; do not stop at the first good one.
   - A message is an answer when its content is a str that is not empty after
     `.strip()`, or a non-empty list, or when "tool_calls", "function_call" or
     "refusal" is truthy.
   - Return None when any message is an answer; else "cut_off" when a choice
     ended with "length"; else "blank".
4. `failure(status: int, code: str, message: str, detail: str) -> JSONResponse`
   returns `JSONResponse(status_code=status, content=...)` where the content is
   a dict with "detail": detail and "error": a dict with "message": message,
   "type": "vortex_error", "code": code.

Narrow JSON values with `isinstance`. Self-verify: content "<think>a</think>b"
becomes "b"; content None with finish_reason "length" gives "cut_off"; ruff and
mypy are clean.

### T2 — src/vortex/app.py (use them in chat_completions)

Edit only `chat_completions` in `src/vortex/app.py`, plus one import directly
before `from .catalog import`: `from .answers import clean_answer, failure`.
Every `raise HTTPException(...)` in it becomes `return failure(status, code,
message, detail)`; status and detail stay as they are now.

In `if model == "auto":`
1. 503: "no_model_loaded", "No model is loaded in Vortex."
2. All three 504s in `_try_candidate`: "model_too_slow", "The model took too
   long to answer."
3. `_try_candidate` returns `Response | tuple[int, bytes, str] | str | None`.
4. Its non-streaming 200 part, in this order: `json.loads` as now; if
   `response_data` is not a dict, `return "blank"`; `problem =
   clean_answer(response_data)`, and if it is not None, `return problem`; only
   now `history.used(entry.public_id)`; set "model" as now; return the
   `Response` with `content=json.dumps(response_data).encode("utf-8")`.
5. Before the candidate loop set `no_answer = False`. In the loop, after the
   tuple case: `elif result == "cut_off":` return failure(502, "no_answer", "The
   model reached the length limit before it answered. Raise max_tokens.", "no
   answer before the length limit"); `elif isinstance(result, str):` set
   `no_answer = True`. The last `elif result is not None` stays.
6. After the loop the `last_http_error` return stays first. Then, if
   `no_answer`: failure(502, "no_answer", "The model gave an empty answer.", "no
   answer from any loaded model"). Then the old 502: "model_failed", "No loaded
   model could be reached."

For a named model
7. 404: "model_not_available", f"Model {model!r} is not available: it is not
   loaded in Vortex."
8. 409: "model_changed", "The loaded model is not the one asked for."
9. Both 502s: "model_failed", "The model could not be reached."
10. Streaming, `upstream.status_code != 200`: put only `await upstream.aread()`
   in a `try`; `except httpx.RequestError as exc` returns failure(502,
   "model_failed", "The model stopped while replying.", f"upstream connection
   failed: {exc}"); `finally` closes `upstream`, then `client`. Then read
   content, status and media and return as now.

Self-verify: an unknown model name gives 404 with error code
"model_not_available"; ruff and mypy are clean.
