# ERD-DELTA v83 — engine updates, correct engine_updates.py

## Changed acceptance criteria

- AC-122: one scan or update at a time (updates).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/engine_updates.py` — EDIT: small corrections.
- `src/vortex/engine_versions.py` — as in the standing briefs.
- `src/vortex/engine_install.py` — as in the standing briefs.
- `src/vortex/engine_routes.py` — as in the standing briefs.
- `src/vortex/engine_ui.py` — as in the standing briefs.
- `src/vortex/engine_script.py` — as in the standing briefs.
- `src/vortex/ui.py` — as in the standing briefs.
- `src/vortex/app.py` — as in the standing briefs.

Repair diagnosis for `src/vortex/engine_updates.py`: it declares its own `ENGINES` instead of importing the real one, a scan ignores a running activity, and giving up leaves engines queued for ever | no other module is at fault: the finished files pass all their tests and the later ones are not built yet | mypy is clean and tests/test_engine_updates.py passes after the replacements in the brief

Repair strategy for `src/vortex/engine_updates.py`: do not write the file again; keep the landed file and apply only the literal replacements in the brief

## Test-to-file mapping

* `tests/test_engine_updates.py::test_one_thing_at_a_time`
    -> `src/vortex/engine_updates.py`

## Task DAG

Task order: T3 (src/vortex/engine_updates.py)

`src/vortex/engine_updates.py` depends on `src/vortex/engine_versions.py`, `src/vortex/engine_install.py`

## Coder briefs (verbatim)

### T3 — src/vortex/engine_updates.py (replaces)

`src/vortex/engine_updates.py` exists and is nearly right. Make only these 9 edits, each a literal
replacement of lines that occur once; change nothing else.

1. Replace
```python
from .engine_versions import Engine,
```
with
```python
from .engine_versions import ENGINES, Engine,
```
2. Replace
```python
ENGINES: tuple[Engine, ...] = (
    Engine(
        name="llama.cpp",
        title="llama.cpp",
        runtime="llama",
        package="llama.cpp",
        folder="llama.cpp",
    ),
    Engine(
        name="whisper.cpp",
        title="whisper.cpp",
        runtime="whisper",
        package="whisper.cpp",
        folder="whisper.cpp",
    ),
)
```
with
```python

```
3. Replace
```python
        self._error: str | None = None
```
with
```python
        self._error: str = ""
```
4. Replace
```python
            self._activity = "scan"
            self._error = None
```
with
```python
            if self._activity != "":
                raise EngineBusy("a scan is running" if self._activity == "scan" else "an update is running")
            self._activity = "scan"
            self._error = ""
            self._status.clear()
            self._message.clear()
```
5. Replace
```python
            self._activity = "update"
            self._error = None
            for name in ENGINES:
                self._status[name.name] = ""
                self._message[name.name] = ""
```
with
```python
            self._activity = "update"
            self._error = ""
            self._status.clear()
            self._message.clear()
```
6. Replace
```python
            remaining = list(names)
```
with
```python
            remaining = list(dict.fromkeys(names))
```
7. Replace
```python
                while remaining:
```
with
```python
                while remaining and not self._event.is_set():
```
8. Replace
```python
                            break
```
with
```python
                            still_waiting.append(name)
                            continue
```
9. Replace
```python
                                self._status[name] = "updating"
```
with
```python
                                self._status[name] = "updating"
                                self._message[name] = ""
```
