"""Tests for the Step class."""
# Ruff is confused by test fixtures
# ruff: noqa: F811

from conatus_browser.browser.full import FullBrowser
from conatus_browser.browser.post_processing.screenshot import (
    get_base64_screenshot,
    get_img_screenshot,
)
from conatus_browser.browser.simple import SimpleBrowser
from conatus_browser.browser.step import Step

from .fixtures import (  # noqa: F401
    browser_that_saves,  # pyright: ignore[reportUnusedImport]
    full_browser,  # pyright: ignore[reportUnusedImport]
    simple_browser,  # pyright: ignore[reportUnusedImport]
    test_example_com_url,
)

############################################################################
# STEP MANAGEMENT
############################################################################


def test_browser_new_step_manual(full_browser: FullBrowser) -> None:
    step = Step(
        full_browser.current_page.pw_page, full_browser.config, last_step_n=999
    )
    assert step.artifacts.new_download is None


def test_browser_current_step_no_download(full_browser: FullBrowser) -> None:
    step = full_browser.current_step
    assert step.artifacts.new_download is None


############################################################################
# SCREENSHOT MANAGEMENT
############################################################################


def test_browser_save_all(browser_that_saves: SimpleBrowser) -> None:
    _ = browser_that_saves.goto(test_example_com_url)


def test_browser_get_screenshot(simple_browser: SimpleBrowser) -> None:
    simple_browser.b.config.step.take_screenshots = True
    _ = simple_browser.goto(test_example_com_url)
    screenshot = get_img_screenshot(simple_browser.page.pw_page)
    assert screenshot is not None
    assert simple_browser.last_screenshot == screenshot

    screenshot_b64 = get_base64_screenshot(screenshot)
    assert screenshot_b64 is not None
    assert screenshot_b64 == simple_browser.last_screenshot_b64
