"""Tests for drawing nodes in the browser."""

import logging
from pathlib import Path

import pytest

from conatus.actions.preloaded.browsing import (
    add_nodes_to_set,
    browser_click_node,
)
from conatus.utils.browser.simple import SimpleBrowser

logger = logging.getLogger("conatus")


THIS_FOLDER = Path(__file__).parent
TESTS_FOLDER = THIS_FOLDER.parent
LISTENER_HTML = TESTS_FOLDER / "fixtures" / "listener.html"
EXAMPLE_COM_HTML: Path = TESTS_FOLDER / "fixtures" / "example_com.html"
HN_JOBS_HTML: Path = TESTS_FOLDER / "fixtures" / "hn_jobs.html"

test_url = f"file://{HN_JOBS_HTML}"
test_url_title = "Example Domain"
test_url_with_inputs = "https://inputtypes.com/"

########################
# FIXTURES
########################


@pytest.fixture
def browser_with_nodes() -> SimpleBrowser:
    browser = SimpleBrowser(
        config={
            "page": {
                "soft_timeout": 0.5,
                "time_delta": 0.1,
                "new_page_timeout": 0.2,
                "stability_threshold": 0.01,
            },
            "step": {"draw_boxes": True},
        },
    )
    return browser.goto(test_url)


########################
# NODE DRAWING TESTS
########################


def test_browser_draw_nodes(browser_with_nodes: SimpleBrowser) -> None:
    assert len(browser_with_nodes.page.last_step.input_click_nodes) == 58  # noqa: PLR2004


def test_browser_add_nodes_to_set(browser_with_nodes: SimpleBrowser) -> None:
    new_set = add_nodes_to_set(
        browser_with_nodes,
        node_ids={1, 2, 3},
    )
    assert len(new_set) == 3  # noqa: PLR2004
    new_new_set = add_nodes_to_set(
        browser_with_nodes,
        node_ids={4, 5, 6},
        existing_set=new_set,
    )
    assert len(new_new_set) == 6  # noqa: PLR2004
    assert len(new_set) == 3  # noqa: PLR2004


def test_browser_click_node(browser_with_nodes: SimpleBrowser) -> None:
    browser_click_node(
        browser_with_nodes,
        node_id=7,
    )
    assert browser_with_nodes.page_title == ("BODY")
    _ = browser_with_nodes.back()
    assert browser_with_nodes.page_title == ("jobs | Hacker News")
