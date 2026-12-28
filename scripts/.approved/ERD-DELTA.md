# ERD-DELTA v100 — the first word of an old result is dimmed too

## Changed acceptance criteria

- AC-140: all three speeds of an old result are dimmed.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/speed_ui.py` — EDIT: the first-word time of an old result is dimmed.

Repair diagnosis for `src/vortex/speed_ui.py`: the rule `td.old > td.cell` looks for a cell inside a cell, which never exists, so the first-word time stays bright | no other module is at fault: only the style and that cell are involved | in a browser the first-word time of an old result has the same strength as its other two numbers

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

- The time under "First word" of an old result must look as dim as its other two numbers. The style now has a part, `td.old > td.cell`, that never matches: `old` and `cell` stand on the same table cell, and a cell is never inside another cell. Remove that part.
- In `render`, the first-word time stands directly in its table cell. Put the time, with its unit, in an inline element of its own inside the cell, with a new class name of your choice, for new and old results alike. A row without a result keeps its dash as it is.
- Extend the rule that dims `td.old .val` so that it also dims that new element inside `td.old`. Do not make the table cell itself see-through: its background must stay like its neighbors'.

Self-verify: the new class name occurs in the style and in `render`; the first-word time of a new result has no rule that dims it.
