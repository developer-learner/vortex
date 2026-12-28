# ERD-DELTA v96 — the speed test uses everyday tasks, corrected test

## Changed acceptance criteria

- AC-138: everyday tasks instead of counting.
- AC-139: a result says which tasks it was measured with.
- AC-140: old results are marked and not compared.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/speedtest.py` — EDIT: four everyday tasks; the result says so.
- `src/vortex/speed_ui.py` — EDIT: old results are marked and kept out of the comparison.

Repair diagnosis for `src/vortex/speedtest.py`: the coder's file was right; the test asked for the word "business", which the brief did not | no other module is at fault: `src/vortex/speed_ui.py` is not built yet | tests/test_speedtest.py passes with the landed file and the corrected test

Repair strategy for `src/vortex/speedtest.py`: keep the landed file; the test is corrected

## Test-to-file mapping

* `tests/test_speedtest.py::test_measure_asks_everyday_tasks_one_by_one_then_together`
    -> `src/vortex/speedtest.py`
* `tests/test_speedtest.py::test_the_tasks_are_everyday_work_not_counting`
    -> `src/vortex/speedtest.py`
* `tests/test_speedtest.py::test_one_at_a_time_is_all_tokens_over_all_time`
    -> `src/vortex/speedtest.py`
* `tests/test_speedtest.py::test_a_saved_result_says_which_tasks_it_was_measured_with`
    -> `src/vortex/speedtest.py`
* `tests/test_speed_everyday.py::test_the_page_explains_the_tasks_and_the_mark`
    -> `src/vortex/speed_ui.py`
* `tests/test_speed_everyday.py::test_only_old_results_are_marked`
    -> `src/vortex/speed_ui.py`
* `tests/test_speed_everyday.py::test_best_picks_use_new_results_only`
    -> `src/vortex/speed_ui.py`
* `tests/test_speed_everyday.py::test_old_results_sort_after_new_ones_both_ways`
    -> `src/vortex/speed_ui.py`

## Task DAG

Task order: T1 (src/vortex/speedtest.py) -> T2 (src/vortex/speed_ui.py)

`src/vortex/speed_ui.py` depends on `src/vortex/speedtest.py`

## Coder briefs (verbatim)

### T1 — src/vortex/speedtest.py (replaces)

`src/vortex/speedtest.py` exists and an earlier attempt at this change is already in it. Where a point below already holds, leave the code as it is; when all of them hold, reply that no changes are needed. Before the change every request asked the model to count from one to twenty. Counting is so easy to guess ahead that some engines look faster than they are in real work. Change the test to everyday tasks.

- Replace the constant `PROMPT` with a public constant `TASKS`, a tuple of exactly four different strings. Each is one user message that asks for enough text to fill 256 tokens. In this order: a short story; a small Python program (use the word Python); business advice for a small business, such as a bakery; an email. Write them yourself. Nothing about counting.
- `measure(endpoint, model)` keeps its signature, its three result keys, its rounding and its errors. It now does three things in this order:
  1. Times one request limited to 1 token, with the first task. That is `first_token_s`, as now.
  2. Sends the four tasks one after another, in order, each limited to `MAX_TOKENS`. `single_tps` is the sum of their completion tokens divided by the wall time of all four together. It is not the average of four speeds.
  3. Sends the same four tasks at the same time, one request per task, each limited to `MAX_TOKENS`. `multi_tps` is worked out as now.
- Every request still has one user message, temperature 0 and no streaming. The helpers that build and send a request need to be told which task to ask.
- `save_result` also puts the field `tasks` with the value "everyday" in the stored and returned record, beside `tested_at`. `load_results` stays as it is: a record without `tasks` is an old one and is left alone.
- `MAX_TOKENS` stays 256 and `CONCURRENCY` stays 4. Bring the text at the top of the file and the comment on the prompt in line with the new behavior.

Self-verify: the name `PROMPT` is nowhere in the file; 9 requests are sent for one model.

### T2 — src/vortex/speed_ui.py (replaces)

`src/vortex/speed_ui.py` exists. Test results stored from now on carry the field `tasks` with the value "everyday". A result without it was measured with an older, easier question and cannot be compared. Make the Test Speed side of the page show that. Change nothing else.

- A result is old when it exists and its `tasks` is not "everyday". Decide this in one small script function that takes the result, named `res` as elsewhere in the script, and use it everywhere below.
- In the table (`render`), when a row's result is old: the cells of all three speeds (one at a time, four at once, first word) get the class `old`, and the test date is followed by a small label with the text "old test". The label's `title` says that it was measured with an easier question and to test again to compare. The numbers stay. Rows with a new result or none look as now.
- Style: `.old` dims the cell but keeps it readable. The label is small, bordered and in the page's `--warn` color, in the manner of `.badge`, with its own class name, which must not be `old`.
- Best picks (`bestPick`): old results do not count. When no new result exists, the cards say "no model tested yet", as they do now for no results.
- Sorting in `render`: when the sort column is `single`, `multi` or `first`, rows with an old result come after all rows with a new result, in both directions, and before rows without a result. Among themselves they keep the chosen direction. Sorting by any other column stays as now.
- The explanation in `.method` still speaks of one fixed prompt. Say instead, in plain words, that each model does the same four everyday tasks (a story, a small program, business advice, an email), up to 256 tokens each, at temperature 0; "One at a time" is one task after another; "Four at once" is all four together, total tokens ÷ time; "First word" is the time for a 1-token reply; and "old test" marks a result from an earlier, easier question, so test that model again before comparing. Use the words "everyday tasks". The words "fixed prompt" go.

Self-verify: the script reads `res.tasks`; every other field it reads from `row` and `res` is one it reads today.
