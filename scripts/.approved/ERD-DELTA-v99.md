# ERD-DELTA v99 — the first word of an old result is dimmed too

## Changed acceptance criteria

- AC-140: all three speeds of an old result are dimmed.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/speed_ui.py` — EDIT: the first-word time of an old result is dimmed.

Repair diagnosis for `src/vortex/speed_ui.py`: the style dims `.val` and the bar, and the first-word cell has neither, so its time stays bright | no other module is at fault: only the style and that cell are involved | in a browser all three speeds of an old result look dimmed, and tests/test_speed_everyday.py passes

Repair strategy for `src/vortex/speed_ui.py`: keep the landed file and correct the one thing in the brief

## Test-to-file mapping

* `tests/test_speed_everyday.py::test_the_page_explains_the_tasks_and_the_mark`
    -> `src/vortex/speed_ui.py`
* `tests/test_speed_everyday.py::test_no_quote_ends_a_piece_of_the_table_too_early`
    -> `src/vortex/speed_ui.py`
* `tests/test_speed_everyday.py::test_a_click_on_the_test_tables_own_head_sorts_it`
    -> `src/vortex/speed_ui.py`
* `tests/test_speed_everyday.py::test_bars_share_one_scale`
    -> `src/vortex/speed_ui.py`
* `tests/test_speed_everyday.py::test_only_old_results_are_marked`
    -> `src/vortex/speed_ui.py`
* `tests/test_speed_everyday.py::test_best_picks_use_new_results_only`
    -> `src/vortex/speed_ui.py`
* `tests/test_speed_everyday.py::test_old_results_sort_after_new_ones_both_ways`
    -> `src/vortex/speed_ui.py`

## Task DAG

Task order: T2 (src/vortex/speed_ui.py)

## Coder briefs (verbatim)

### T2 — src/vortex/speed_ui.py (replaces)

`src/vortex/speed_ui.py` exists and is nearly right. Correct one thing; change nothing else.

- In a row with an old result, the times under "First word" are as bright as those of a new result, while the other two speeds are dimmed. The first-word cell holds plain text, with neither `.val` nor a bar in it, so the rule for `td.old` does not reach it. Make it look as dim as the other two numbers. As before, the cell's own background must not become see-through: a ticked row keeps one even background. The first-word times of new results stay bright, and `.val` keeps its fixed width in the bars only.

Self-verify: the numbers in the other two cells are not dimmed twice.
