# ERD-DELTA v82 — engine updates, correct engine_install.py

## Changed acceptance criteria

- AC-121: the other engines are upgraded by Homebrew (install).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/engine_install.py` — EDIT: one correction.
- `src/vortex/engine_versions.py` — as in the standing briefs.
- `src/vortex/engine_updates.py` — as in the standing briefs.
- `src/vortex/engine_routes.py` — as in the standing briefs.
- `src/vortex/engine_ui.py` — as in the standing briefs.
- `src/vortex/engine_script.py` — as in the standing briefs.
- `src/vortex/ui.py` — as in the standing briefs.
- `src/vortex/app.py` — as in the standing briefs.

Repair diagnosis for `src/vortex/engine_install.py`: `install_engine` looks an engine up with `ENGINES[version.name]`, but `ENGINES` is a tuple of `Engine`, so mypy refuses it and the upgrade fails | no other module is at fault: `src/vortex/engine_versions.py` passes all its tests and declares `ENGINES: tuple[Engine, ...]` | mypy is clean and tests/test_engine_install.py passes after the one replacement in the brief

Repair strategy for `src/vortex/engine_install.py`: do not write the file again; keep the landed file and apply only the one literal replacement in the brief

## Test-to-file mapping

* `tests/test_engine_install.py::test_the_other_engines_are_upgraded_by_homebrew_one_at_a_time`
    -> `src/vortex/engine_install.py`

## Task DAG

Task order: T2 (src/vortex/engine_install.py) -> T3 (src/vortex/engine_updates.py)

`src/vortex/engine_install.py` depends on `src/vortex/engine_versions.py`
`src/vortex/engine_updates.py` depends on `src/vortex/engine_versions.py`, `src/vortex/engine_install.py`

## Coder briefs (verbatim)

### T2 — src/vortex/engine_install.py (replaces)

`src/vortex/engine_install.py` exists and is right except for one line. Make
only this edit; change nothing else. In `install_engine` replace
```python
        package = ENGINES[version.name].package
```
with
```python
        package = next(engine.package for engine in ENGINES if engine.name == version.name)
```
Self-verify: `ENGINES` is a tuple of `Engine`; ruff and mypy are clean.

### T3 — src/vortex/engine_updates.py (replaces)

Create `src/vortex/engine_updates.py`: docstring, `__all__ = ["EngineBusy", "EngineUpdates"]`, ENGINES is a tuple, `class EngineBusy(RuntimeError)`.
`EngineUpdates(in_use, versions=read_versions, install=install_engine, wait_seconds: float = 5.0)`; type the first three as Callables: in_use from Engine to list[str], versions to list[EngineVersion], install from EngineVersion to None. One `threading.Lock` guards all state and is never held while calling in_use, versions or install. State: activity "", "scan" or "update"; error; scanned; found versions by name; status and message by name; held engine name; a `threading.Event` for giving up.
- `view() -> dict`: keys "activity", "scanned", "error", "engines"; "engines" lists found engines in ENGINES order with keys name, title, current, latest, newer, status, message. Status is "", "queued", "waiting", "updating", "updated" or "failed".
- `installing() -> Engine | None`: the held engine.
- `scan()`: begin "scan", then a daemon thread calls `versions(refresh=True)`, stores the versions and sets scanned. On an exception keep the old list and set error to `str(exc)`. At the end activity is "".
- `start(names: list[str])`: ValueError starting with "no newer version" when names is empty or one is not found or not newer; check this before beginning. Begin "update" with each name "queued", then a daemon thread works.
- Beginning, under one lock: EngineBusy "a scan is running" or "an update is running" when activity is not ""; else set activity, clear error, all statuses and the event.
- `cancel()`: set the event.
The update thread goes through the names in rounds until none is left. For each name, unless the event is set: hold the engine FIRST, then ask `in_use(engine)`.
  a. Someone uses it: status "waiting", message "in use by " + names joined with ", "; it stays for the next round.
  b. Free: status "updating", `install(version)`, then `versions(refresh=False)`. Not in that list: failed, "it can no longer be found"; still newer: failed, f"still at {current}"; else store the version, status "updated", message "".
  c. Any exception: status "failed" with `str(exc)`; go on with the next name.
  Always release the hold after each name (`finally`).
Between rounds call `event.wait(wait_seconds)`. When the event is set, names still left get status "" and message "". At the end activity is "" (`finally`).
Catch `Exception` only together with `logger.exception(...)`.
