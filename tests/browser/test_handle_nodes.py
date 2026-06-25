"""Tests for handling nodes in the browser."""
# ruff: noqa: F811

import pytest

from conatus_browser.browser.simple import SimpleBrowser

from .fixtures import (
    impatient_browser,  # noqa: F401 # pyright: ignore[reportUnusedImport]
    test_simple_with_node_title,
    test_simple_with_node_url,
    test_super_simple_title,
)


def test_browser_handle_nodes(impatient_browser: SimpleBrowser) -> None:
    _ = impatient_browser.goto(test_simple_with_node_url)
    assert impatient_browser.page_title == test_simple_with_node_title
    input_click_nodes = impatient_browser.page.last_step.input_click_nodes
    assert len(input_click_nodes) == 1
    assert input_click_nodes[0]["is_input"] is False
    assert input_click_nodes[0]["is_clickable"] is True
    old_page = impatient_browser.page
    impatient_browser.page.click_node(0)
    pages = impatient_browser.b.contexts[0].pages
    assert len(pages) == 1 + 1
    assert pages[0] == old_page
    assert pages[1].last_step.input_click_nodes == {}
    assert impatient_browser.page_title == test_super_simple_title


def test_browser_handle_nodes_no_nodes(
    impatient_browser: SimpleBrowser,
) -> None:
    with pytest.raises(
        ValueError, match="Node id 0 not found in input click nodes"
    ):
        impatient_browser.page.click_node(0)
