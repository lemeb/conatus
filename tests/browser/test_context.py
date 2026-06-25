"""Tests for the BrowserContext class."""
# Ruff is confused by test fixtures
# ruff: noqa: F811

from typing import TYPE_CHECKING, cast

import pytest

from conatus_browser.browser.config import BrowserConfig
from conatus_browser.browser.context import BrowserContext
from conatus_browser.browser.full import FullBrowser
from conatus_common.run_async import run_async

from .fixtures import (  # noqa: F401
    full_browser,  # pyright: ignore[reportUnusedImport]
)

if TYPE_CHECKING:
    import asyncio


@pytest.fixture
def test_browser_new_context(full_browser: FullBrowser) -> BrowserContext:
    pw = full_browser.pw
    instance = full_browser.instance
    return BrowserContext(pw, instance, BrowserConfig())


def test_init_circum_measures_twice(
    test_browser_new_context: BrowserContext,
) -> None:
    _ = run_async(
        test_browser_new_context._init_circumvention_measures(),  # pyright: ignore[reportPrivateUsage]
        loop=cast(
            "asyncio.AbstractEventLoop",
            test_browser_new_context.bc._loop,  # pyright: ignore[reportPrivateUsage]
        ),
    )
