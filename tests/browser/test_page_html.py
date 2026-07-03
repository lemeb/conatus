"""Tests for SimpleBrowser.page_html()."""
# Ruff is confused by test fixtures
# ruff: noqa: F811

from pathlib import Path

from conatus_browser.browser.simple import SimpleBrowser

from .fixtures import (
    impatient_browser,  # noqa: F401 # pyright: ignore[reportUnusedImport]
)

_JS_RENDERED_HTML = (
    Path(__file__).parent.parent / "fixtures" / "js_rendered.html"
)


def test_page_html_returns_rendered_html(
    impatient_browser: SimpleBrowser,
) -> None:
    """page_html() returns the live DOM serialized *after* JavaScript ran."""
    _ = impatient_browser.goto(f"file://{_JS_RENDERED_HTML}")
    html = impatient_browser.page_html()
    assert "<html" in html.lower()
    # The script rewrites the marker on load; the rendered HTML reflects that,
    # the raw file content does not.
    assert "RENDERED_BY_JS" in html
    assert "PLACEHOLDER" not in html
