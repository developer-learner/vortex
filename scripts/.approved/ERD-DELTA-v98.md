# ERD-DELTA v98 — the Test Speed table sorts again

## Changed acceptance criteria

- AC-140: old results are marked and not compared, also when sorting.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/speed_ui.py` — EDIT: the table hears a click on its own head; dimmed cells keep their background.

Repair diagnosis for `src/vortex/speed_ui.py`: since the Live Speed table (v90) stands first in the page, the listener on the first `thead` hears the wrong table; the stand-in page of the tests gave any `thead` and could not see it | no other module is at fault: the Live Speed table listens on its own id | a click in a real browser sorts the table, and tests/test_speed_everyday.py passes

Repair strategy for `src/vortex/speed_ui.py`: keep the landed file and correct the two things in the brief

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

`src/vortex/speed_ui.py` exists and is nearly right. Correct two things; change nothing else.

- A click on a column title of the Test Speed table does not sort it. The page has two tables. The script listens on the first `thead` of the page, and that one belongs to Live Speed, which stands first. Give the `thead` of the Test Speed table, the one with the `sortable` titles inside `testview`, the id `testhead`, and let the script listen on that element, found by its id. What happens on a click stays as it is.
- In a row that is ticked, the background of the dimmed cells of an old result differs from the rest of the row, because `td.old` makes the whole cell see-through, background included. Dim only what stands in the cell: the numbers, and the bar inside `.bar`. The cell's own background stays like its neighbors'. The class `old` stays on the cell, and the numbers must stay readable.

Self-verify: `testhead` occurs once in the HTML and once in the script; the script no longer looks for an element by the bare name `thead`.
