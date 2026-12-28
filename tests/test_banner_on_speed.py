"""The Speed page has the shared banner and its width (AC-132)."""

from vortex.banner_ui import BANNER_CSS, banner

from vortex.speed_ui import SPEED_PAGE


def test_the_speed_page_has_the_shared_banner_once() -> None:
    assert SPEED_PAGE.count("<header>") == 1 and SPEED_PAGE.count(banner("/speed")) == 1
    assert SPEED_PAGE.count(BANNER_CSS) == 1
    assert "<!-- banner" not in SPEED_PAGE and "/* banner" not in SPEED_PAGE


def test_the_speed_page_is_as_wide_as_the_banner() -> None:
    assert "max-width: 1600px" in SPEED_PAGE[SPEED_PAGE.rindex("main {"):][:80]
