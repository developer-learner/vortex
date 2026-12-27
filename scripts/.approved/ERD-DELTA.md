# ERD-DELTA v81 — engine updates, correct engine_versions.py

## Changed acceptance criteria

- AC-116: an engine that is not installed is left out (versions).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/engine_versions.py` — EDIT: four small corrections.
- `src/vortex/engine_install.py` — as in v80, from its v80 brief.
- `src/vortex/engine_updates.py` — as in v80, from its v80 brief.
- `src/vortex/engine_routes.py` — as in v80, from its v80 brief.
- `src/vortex/engine_ui.py` — as in v80, from its v80 brief.
- `src/vortex/engine_script.py` — as in v80, from its v80 brief.
- `src/vortex/ui.py` — as in v80, from its v80 brief.
- `src/vortex/app.py` — as in v80, from its v80 brief.

Repair diagnosis for `src/vortex/engine_versions.py`: an engine without an installed version is returned with an empty `current` | no other module is at fault: the other files are not built yet and the test calls `read_versions` directly | tests/test_engine_versions.py passes after the four edits in the brief

Repair strategy for `src/vortex/engine_versions.py`: do not write the file again; keep the landed file and apply only the four literal replacements in the brief, each anchored on existing lines

## Test-to-file mapping

* `tests/test_engine_versions.py::test_an_engine_that_is_not_installed_is_left_out`
    -> `src/vortex/engine_versions.py`

## Task DAG

Task order: T1 (src/vortex/engine_versions.py)

## Coder briefs (verbatim)

### T1 — src/vortex/engine_versions.py (replaces)

`src/vortex/engine_versions.py` exists and is nearly right. Make only these
four edits; change nothing else.

1. In `run_command` replace
```python
    program = argv[0] if argv else ""
```
   with
```python
    program = Path(argv[0]).name
```
2. Replace the whole body of `_version_tuple` with
```python
    return tuple(int(number) for number in re.findall(r"\d+", version))
```
3. In `read_versions` replace the lines from `current = ""` up to and including
   `current = last_installed.get("version", "")` with
```python
            current = linked_keg or (installed[-1]["version"] if installed else "")
            if not current:
                continue
```
4. Put the statement `versions_by_name["omlx"] = EngineVersion(...)` under
   `if omlx_current:`, indented by four more spaces.

Self-verify: an app folder that does not exist gives no "omlx" in the result; a
formula with "linked_keg" null and "installed" empty is left out; ruff is clean.
