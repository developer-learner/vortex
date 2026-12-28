# ERD-DELTA v93 — one banner, correct speed_ui.py

## Changed acceptance criteria

- AC-132: one banner on every page (Speed).

## Superseded acceptance criteria

None.

## Changed files

- `src/vortex/speed_ui.py` — EDIT: the shared banner at the top instead of at the end.

Repair diagnosis for `src/vortex/speed_ui.py`: the landed file has the shared banner before `</main>` and still has its own old header after `<body>` | no other module is at fault: the five finished files pass their tests | tests/test_banner_on_speed.py passes after the 2 replacements in the brief

Repair strategy for `src/vortex/speed_ui.py`: keep the landed file and apply only the literal replacements in the brief

## Test-to-file mapping

* `tests/test_banner_on_speed.py::test_the_speed_page_has_the_shared_banner_once`
    -> `src/vortex/speed_ui.py`

## Task DAG

Task order: T6 (src/vortex/speed_ui.py)

## Coder briefs (verbatim)

### T6 — src/vortex/speed_ui.py (replaces)

`src/vortex/speed_ui.py` exists and is nearly right: the banner stands at the end of the page and has to go to the top.
Make only these 2 edits, each a literal replacement of lines that occur once; change nothing else.

1. Replace
```
<body>
<header>
  <h1>vortex</h1>
  <span class="sub">speed</span>
  <nav><a href="/">Models</a><a class="on">Speed</a></nav>
  <span class="sub" style="margin-left:auto">:9000</span>
</header>
<main>
```
with
```
<body>
""" + banner("/speed") + """<main>
```

2. Replace
```
""" + banner("/speed") + """</main>
<footer>
```
with
```
</main>
<footer>
```
