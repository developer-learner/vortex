# ERD-DELTA v85 — engine updates, correct engine_script.py

## Changed acceptance criteria

- AC-118: an engine in use waits and says why (routes, page).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/engine_script.py` — EDIT: small corrections.
- `src/vortex/engine_versions.py` — NO EDIT NEEDED: finished, accepted as it is.
- `src/vortex/engine_install.py` — NO EDIT NEEDED: finished, accepted as it is.
- `src/vortex/engine_updates.py` — NO EDIT NEEDED: finished, accepted as it is.
- `src/vortex/engine_routes.py` — NO EDIT NEEDED: finished, accepted as it is.
- `src/vortex/engine_ui.py` — NO EDIT NEEDED: finished, accepted as it is.
- `src/vortex/ui.py` — NO EDIT NEEDED: finished, accepted as it is.
- `src/vortex/app.py` — EDIT: one blank line; the routes are already connected.

Repair diagnosis for `src/vortex/engine_script.py`: the text is not a raw string, so every escaped quote is lost and the browser cannot read the script; the waiting colour is on the tick box instead of the words | no other module is at fault: the finished files pass all their tests and the later ones are not built yet | mypy is clean and tests/test_engine_script.py passes after the replacements in the brief

Repair strategy for `src/vortex/engine_script.py`: do not write the file again; keep the landed file and apply only the literal replacements in the brief

Repair diagnosis for `src/vortex/app.py`: the file is right; the test named its fixture `page`, the name the browser plugin of the build machine takes for a real browser page | no other module is at fault: the same code passes all its tests where that plugin is absent | tests/test_engine_routes.py passes with the fixture renamed to `desk`

Repair strategy for `src/vortex/app.py`: the test is corrected in this version; the file only gets one blank line and no other change

## Test-to-file mapping

* `tests/test_engine_script.py::test_the_script_uses_the_panel_and_keeps_itself_current`
    -> `src/vortex/engine_script.py`
* `tests/test_engine_routes.py::test_scan_then_update_the_ticked_engine`
    -> `src/vortex/app.py`
* `tests/test_engine_routes.py::test_a_wrong_choice_is_refused_with_a_reason`
    -> `src/vortex/app.py`
* `tests/test_engine_routes.py::test_nothing_starts_on_an_engine_while_it_is_replaced`
    -> `src/vortex/app.py`
* `tests/test_engine_routes.py::test_waiting_can_be_given_up_from_the_page`
    -> `src/vortex/app.py`

## Task DAG

Task order: T6 (src/vortex/engine_script.py) -> T8 (src/vortex/app.py)

## Coder briefs (verbatim)

### T6 — src/vortex/engine_script.py (replaces)

`src/vortex/engine_script.py` exists and is nearly right. Make only these 9 edits, each a literal
replacement of lines that occur once; change nothing else.

1. Replace
```python
ENGINE_JS: str = """\
  var engineView
```
with
```python
ENGINE_JS: str = r"""  var engineView
```
2. Replace
```python
        status = "updating\\u2026";
```
with
```python
        status = "updating…";
```
3. Replace
```python
      note.textContent = "scanning\\u2026";
```
with
```python
      note.textContent = "scanning…";
```
4. Replace
```python
        cls = "waiting";
        status = "waiting: " + esc(e.message) + ". Unload it to go on.";
```
with
```python
        status = "<span class=\"waiting\">waiting: " + esc(e.message) + ". Unload it to go on.</span>";
```
5. Replace
```python
      var cls = "";
```
with
```python

```
6. Replace
```python
        cls = "updated";
```
with
```python

```
7. Replace
```python
        cls = "failed";
```
with
```python

```
8. Replace
```python
      html += "<tr><td>"
```
with
```python
      html += "<tr><td class=\"tick\">"
```
9. Replace
```python
        + " aria-label=\"Select " + esc(e.name) + "\" class=\"" + cls + "\""
```
with
```python
        + " aria-label=\"Update " + esc(e.title) + "\""
```

### T8 — src/vortex/app.py (replaces)

`src/vortex/app.py` already connects the engine routes and is right. Make only
this one edit; change nothing else. Replace
```python
    limits = ContextLimits()
    def _ready(entry: CatalogEntry) -> None:
```
with
```python
    limits = ContextLimits()

    def _ready(entry: CatalogEntry) -> None:
```
