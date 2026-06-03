"""Tests for the browser_page_html bridge action."""
# Ruff is confused by test fixtures
# ruff: noqa: F811

from pathlib import Path

from conatus.actions.preloaded.browsing import browser_page_html
from conatus.actions.preloaded.html_helpers import HTML
from conatus.utils.browser.simple import SimpleBrowser

from .fixtures import (
    impatient_browser,  # noqa: F401 # pyright: ignore[reportUnusedImport]
)

_JS_RENDERED_HTML = (
    Path(__file__).parent.parent / "fixtures" / "js_rendered.html"
)


def test_browser_page_html_returns_parseable_html(
    impatient_browser: SimpleBrowser,
) -> None:
    url = f"file://{_JS_RENDERED_HTML}"
    _ = impatient_browser.goto(url)
    html = browser_page_html(browser=impatient_browser)
    assert isinstance(html, HTML)
    assert html.url == url
    # On disk the marker div reads PLACEHOLDER; the soup reflects the post-JS
    # DOM, so the rendered marker differs from the file content.
    raw = _JS_RENDERED_HTML.read_text()
    soup_str = str(html.soup)
    assert ">PLACEHOLDER</div>" in raw
    assert ">PLACEHOLDER</div>" not in soup_str
    assert ">RENDERED_BY_JS</div>" in soup_str
