"""The Engine updates script, read as text; test_ui_engine_updates.py runs it (v80)."""

import re

from vortex.engine_script import ENGINE_JS
from vortex.ui import UI_PAGE


def test_the_script_uses_the_panel_and_keeps_itself_current() -> None:
    for part in ("engineall", "wrapperrows", "enginelatest", "enginetick", "enginestatus", "enginescan", "engineupdate", "enginecancel", "enginenote"):
        assert f'getElementById("{part}")' in ENGINE_JS
    for text in ("/api/engine-updates", '"/scan"', '"/run"', '"/cancel"', "data-engine",
                 "setInterval(pollEngines, POLL_MS)", "renderWrappers(wrapperList)", "listedEngines()"):
        assert text in ENGINE_JS
    assert ENGINE_JS.startswith("  ") and ENGINE_JS.endswith("\n") and "</script" not in ENGINE_JS


def test_the_script_asks_only_for_parts_that_are_on_the_page() -> None:
    asked = set(re.findall(r'getElementById\("([^"]+)"\)', ENGINE_JS))
    assert "wrapperrows" in asked
    assert [part for part in sorted(asked) if f'id="{part}"' not in UI_PAGE] == []
