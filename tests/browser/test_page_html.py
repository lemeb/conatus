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
    # On disk the marker div reads PLACEHOLDER. The inline script rewrites it,
    # and page_html() captures that post-JS DOM, so the rendered marker differs
    # from the file content. That difference is the whole point.
    raw = _JS_RENDERED_HTML.read_text()
    assert ">PLACEHOLDER</div>" in raw
    assert ">PLACEHOLDER</div>" not in html
    assert ">RENDERED_BY_JS</div>" in html
