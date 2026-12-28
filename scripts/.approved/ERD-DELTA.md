# ERD-DELTA v97 — the speed test uses everyday tasks, correct speed_ui.py

## Changed acceptance criteria

- AC-140: old results are marked and not compared.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/speed_ui.py` — EDIT: the script runs; one scale for all bars.

Repair diagnosis for `src/vortex/speed_ui.py`: escaped double quotes in the three speed cells lose their backslash in the Python text, so the browser reports a syntax error; the build machine has no node and could not see it | no other module is at fault: `src/vortex/speedtest.py` passes all its tests | tests/test_speed_everyday.py and tests/test_live_page.py pass on the Mac, where node runs the page

Repair strategy for `src/vortex/speed_ui.py`: keep the landed file and correct the two things in the brief

## Test-to-file mapping

* `tests/test_speed_everyday.py::test_the_page_explains_the_tasks_and_the_mark`
    -> `src/vortex/speed_ui.py`
* `tests/test_speed_everyday.py::test_no_quote_ends_a_piece_of_the_table_too_early`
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

`src/vortex/speed_ui.py` exists and is nearly right. Correct two things in the script function `render`; change nothing else.

- The page's script does not run: the browser stops with a syntax error at the three speed cells. The script stands inside a Python text, and Python removes the backslash from an escaped double quote. The browser then sees a double quote that ends the JavaScript text in the middle of the tag. Write these three cells so that no backslash is needed, in the way the neighboring lines that write a `class` or `title` do it. The cells of an old result must still have the class `old`; a cell of any other row must not.
- The bars of all rows share one scale, as before this change: the highest `single_tps` and the highest `multi_tps` among all results, old ones included. At the moment old results are left out of that maximum, so their bars are too long, or nearly empty when there is no new result. Leaving old results out is right only for the best picks.

Self-verify: there is no backslash followed by a double quote in the lines you changed, and each piece of JavaScript text there begins and ends with the same kind of quote.
