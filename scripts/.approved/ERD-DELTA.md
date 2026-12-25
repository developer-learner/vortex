# ERD-DELTA v69 — context tests end their servers on macOS, tests-only

## Changed acceptance criteria

None. The clean-up in two test files compared whole command lines. macOS
reports the framework path of the interpreter instead of `sys.executable`, so
nothing matched and every host run left about ten small servers running. The
comparison now leaves the interpreter out. No test body changes.

## Superseded acceptance criteria

None.

## Changed files

None. Only `tests/test_context_api.py` and `tests/test_residency_api.py`.

## Test-to-file mapping

Unchanged.
