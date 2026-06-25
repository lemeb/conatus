"""Tests for the inspect_at element hit-test action."""
# Ruff is confused by test fixtures
# ruff: noqa: F811

from conatus.actions.preloaded.browsing import inspect_at
from conatus_browser.browser.simple import SimpleBrowser

from .fixtures import (
    impatient_browser,  # noqa: F401 # pyright: ignore[reportUnusedImport]
    test_simple_with_node_url,
)


def test_inspect_at_finds_node_under_point(
    impatient_browser: SimpleBrowser,
) -> None:
    # simple_with_node.html places a 100x100 button at (left=50, top=50), so
    # (100, 100) lands squarely inside it.
    _ = impatient_browser.goto(test_simple_with_node_url)
    description = inspect_at(browser=impatient_browser, x=100, y=100)
    assert "Click Me" in description
    assert description.startswith("<")


def test_inspect_at_reports_no_node_off_page(
    impatient_browser: SimpleBrowser,
) -> None:
    _ = impatient_browser.goto(test_simple_with_node_url)
    description = inspect_at(browser=impatient_browser, x=99999, y=99999)
    assert "no DOM node found" in description
