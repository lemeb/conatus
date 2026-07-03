"""Tests for the DOM."""
# ruff: noqa: F811

import os

import pytest

from conatus_browser.browser.simple import SimpleBrowser

from .fixtures import (  # noqa: F401
    simple_browser,  # pyright: ignore[reportUnusedImport]
    test_example_com_url,
)


def test_browser_goto_remove_bounds(simple_browser: SimpleBrowser) -> None:
    os.environ["TEST_CHAOS_REMOVE_BOUNDS"] = "1"
    with pytest.raises(ValueError, match="Root node bounds is None"):
        _ = simple_browser.goto(test_example_com_url)
    os.environ["TEST_CHAOS_REMOVE_BOUNDS"] = "0"
