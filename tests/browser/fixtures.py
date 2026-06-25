"""Fixtures for browser tests."""

# NOTE: One constraint of this modular fixture architecture is that
# the fixtures need to be independent of each other. You can't pass
# fixtures to each other.

import logging
from pathlib import Path

import pytest
from dotenv import load_dotenv

from conatus.actions.preloaded.browsing import (
    browser_start,
)
from conatus_browser.browser.config import BrowserConfig
from conatus_browser.browser.full import (
    FullBrowser,
)
from conatus_browser.browser.simple import SimpleBrowser
from tests.utils import recurring_writer

logger = logging.getLogger("conatus")

_ = load_dotenv()

################################################################################
# FIXTURES
################################################################################

TESTS_FOLDER = Path(__file__).parent.parent
LISTENER_HTML = TESTS_FOLDER / "fixtures" / "listener.html"
EXAMPLE_COM_HTML: Path = TESTS_FOLDER / "fixtures" / "example_com.html"
HN_JOBS_HTML: Path = TESTS_FOLDER / "fixtures" / "hn_jobs.html"
SIMPLE_WITH_NODE_HTML: Path = (
    TESTS_FOLDER / "fixtures" / "simple_with_node.html"
)
SUPER_SIMPLE_HTML: Path = TESTS_FOLDER / "fixtures" / "super_simple.html"

test_example_com_url = f"file://{EXAMPLE_COM_HTML}"
test_example_com_title = "Example Domain"
test_url_with_inputs = "https://inputtypes.com/"
test_input_types_title = "Input Type Sandbox"
test_hn_jobs_url = f"file://{HN_JOBS_HTML}"
test_hn_jobs_title = "jobs | Hacker News"
test_simple_with_node_url = f"file://{SIMPLE_WITH_NODE_HTML}"
test_simple_with_node_title = "simple_with_node"
test_super_simple_url = f"file://{SUPER_SIMPLE_HTML}"
test_super_simple_title = "super_simple"


@pytest.fixture
def full_browser() -> FullBrowser:
    return FullBrowser(
        headless=True,
        config=BrowserConfig(
            {
                "page": {
                    "soft_timeout": 0.01,
                    "time_delta": 0.001,
                    "stability_threshold": 0.1,
                },
                "step": {"take_screenshots": False},
            }
        ),
    )


@pytest.fixture
def simple_browser() -> SimpleBrowser:
    browser = SimpleBrowser(headless=True)
    browser.b.config.page.stability_threshold = 0.01
    browser.b.config.page.time_delta = 0.001
    browser.b.config.page.soft_timeout = 0.01
    browser.b.config.step.take_screenshots = False
    return browser


@pytest.fixture
def browser() -> SimpleBrowser:
    return browser_start(headless=True)


@pytest.fixture
def browser_from_action_with_url() -> SimpleBrowser:
    return browser_start(headless=True, url=test_example_com_url)


@pytest.fixture
def impatient_browser() -> SimpleBrowser:
    return SimpleBrowser(
        headless=True,
        config={
            "page": {
                "soft_timeout": 0.5,
                "time_delta": 0.005,
                "new_page_timeout": 0.2,
                "stability_threshold": 0.001,
            },
            "step": {
                "take_screenshots": False,
            },
        },
    )


@pytest.fixture
def browser_that_saves() -> SimpleBrowser:
    return SimpleBrowser(
        headless=True,
        config={
            "page": {
                "soft_timeout": 0.5,
                "time_delta": 0.005,
                "new_page_timeout": 0.2,
                "stability_threshold": 0.001,
            },
            "step": {
                "save_screenshot": True,
                "save_screenshot_b64": True,
                "save_html": True,
            },
        },
        writer=recurring_writer,
    )


@pytest.fixture
def browser_with_hn_jobs_page() -> SimpleBrowser:
    browser = SimpleBrowser(
        config={
            "page": {
                "soft_timeout": 0.5,
                "time_delta": 0.1,
                "new_page_timeout": 0.2,
                "stability_threshold": 0.01,
            },
            "step": {"draw_boxes": True, "take_screenshots": False},
        },
    )
    return browser.goto(f"file://{HN_JOBS_HTML}")
