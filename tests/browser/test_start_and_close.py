"""Tests for starting and closing the browser."""
# Ruff is confused by test fixtures
# ruff: noqa: F811

import pytest

from conatus.actions.preloaded.browsing import (
    browser_close,
)
from conatus_browser.browser.full import (
    FullBrowser,
    get_or_create_playwright_instance,
)
from conatus_browser.browser.simple import SimpleBrowser
from conatus_common.run_async import run_async

from .fixtures import (  # noqa: F401
    full_browser,  # pyright: ignore[reportUnusedImport]
    impatient_browser,  # pyright: ignore[reportUnusedImport]
    simple_browser,  # pyright: ignore[reportUnusedImport]
)

################################################################################
# START AND PLAYWRIGHT INSTANCE MANAGEMENT
################################################################################


def test_async_browser(full_browser: FullBrowser) -> None:
    new_b = run_async(
        FullBrowser.init_async(headless=True),
        loop=full_browser.pw._loop,  # pyright: ignore[reportPrivateUsage, reportAny]
    )
    assert new_b is not None


def test_playwright_instance_is_shared() -> None:
    pw1 = run_async(get_or_create_playwright_instance())
    pw2 = run_async(get_or_create_playwright_instance())
    assert pw1 is pw2


def test_browser_bad_device() -> None:
    with pytest.raises(KeyError, match="'deficient'"):
        _ = SimpleBrowser(
            headless=True,
            # mypy bug here, hence the comment
            config={"context": {"device_type": "deficient"}},
        )


################################################################################
# CLOSE
################################################################################


def test_browser_from_action_close(simple_browser: SimpleBrowser) -> None:
    _ = browser_close(simple_browser)


def test_impatient_browser_close(impatient_browser: SimpleBrowser) -> None:
    _ = impatient_browser.close()
