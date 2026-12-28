"""The Models page has the shared banner and its width (AC-132)."""

from vortex.banner_ui import BANNER_CSS, banner

from vortex.ui import UI_PAGE


def test_the_models_page_has_the_shared_banner_once() -> None:
    assert UI_PAGE.count("<header>") == 1 and UI_PAGE.count(banner("/")) == 1
    assert UI_PAGE.count(BANNER_CSS) == 1
    assert "<!-- banner" not in UI_PAGE and "/* banner" not in UI_PAGE


def test_the_models_page_is_as_wide_as_the_banner() -> None:
    assert "max-width: 1600px" in UI_PAGE[UI_PAGE.rindex("main {"):][:80]
