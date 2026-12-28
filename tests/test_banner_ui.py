"""The banner is the same on every page, but for the open tab (AC-132)."""

from vortex.banner_script import BANNER_SCRIPT
from vortex.banner_ui import BANNER_CSS, banner

MARK = ' aria-current="page"'


def test_only_the_open_tab_differs() -> None:
    models, speed = banner("/"), banner("/speed")
    assert models.replace(MARK, "") == speed.replace(MARK, "")
    assert f'<a href="/"{MARK}>Models</a>' in models and models.count(MARK) == 1
    assert f'<a href="/speed"{MARK}>Speed</a>' in speed and speed.count(MARK) == 1
    assert models.count(BANNER_SCRIPT) == 1 and 'src="data:image/png;base64,' in models


def test_the_banner_stays_in_view_and_never_shifts() -> None:
    assert "position: sticky" in BANNER_CSS and "scrollbar-gutter: stable" in BANNER_CSS
    assert "max-width: 1600px" in BANNER_CSS
