# ERD-DELTA v71 — the estimate keeps its tooltip

## Changed acceptance criteria

- AC-102: the build of v70 marked an estimate with "~" but dropped its tooltip.
  The frozen test now asks for it in the page text too.
- AC-97: no change in behaviour. Its test compared one quote style; both are fine.

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/ui.py` — EDIT: one place in `contextCell`.

## Test-to-file mapping

* `tests/test_ui_model_list.py::test_an_estimated_context_is_marked_with_a_tilde`
    -> `src/vortex/ui.py`
* `tests/test_ui_residency.py::test_a_dropped_model_does_not_read_loaded`
    -> `src/vortex/ui.py`

## Task DAG

Task order: T1 (model_history.py) -> T2 (app.py) -> T3 (ui_model_style.py) -> T4 (ui_model_cells.py) -> T5 (ui.py)

## Coder briefs (verbatim)

### T1 — src/vortex/model_history.py (replaces)

No source edits: the file is complete as it is. Self-verify: it is unchanged.

### T2 — src/vortex/app.py (replaces)

No source edits: the file is complete as it is. Self-verify: it is unchanged.

### T3 — src/vortex/ui_model_style.py (replaces)

No source edits: the file is complete as it is. Self-verify: it is unchanged.

### T4 — src/vortex/ui_model_cells.py (replaces)

No source edits: the file is complete as it is. Self-verify: it is unchanged.

### T5 — src/vortex/ui.py (replaces)

In `src/vortex/ui.py`, function `contextCell`, make one edit. The line

      return '<span class="dim">~</span>' + label;

becomes

      return '<span title="Estimated, not confirmed by a running server">'
        + '<span class="dim">~</span>' + label + "</span>";

Everything else in the file stays as it is. Self-verify: the page text holds
"Estimated, not confirmed by a running server" once; ruff is clean.
