"""The engine cells, read as text; test_ui_engine_updates.py runs them (v88)."""

from vortex.engine_cells import ENGINE_CELLS_JS


def test_the_cells_say_what_an_engine_does_and_escape_it() -> None:
    for name in ("engineOf", "listedEngines", "canChoose", "engineStatus", "engineCells"):
        assert ENGINE_CELLS_JS.count(f"  function {name}(") == 1
    for text in ("esc(e.message)", "esc(e.current)", "esc(e.latest)", "nm(w.version)", "data-engine", "next in line",
                 "Unload it to go on.", "up to date", "newer version", '"llama-server"'):
        assert text in ENGINE_CELLS_JS
    assert ENGINE_CELLS_JS.startswith("  function ") and ENGINE_CELLS_JS.endswith("}\n")
    assert "</script" not in ENGINE_CELLS_JS
