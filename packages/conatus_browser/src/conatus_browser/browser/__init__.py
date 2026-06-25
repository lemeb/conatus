"""Package for browser utilities."""

import os

from conatus_browser.browser.full import FullBrowser
from conatus_browser.browser.simple import SimpleBrowser
from conatus_browser.browser.simple import SimpleBrowser as Browser

if "PYTEST_CURRENT_TEST" not in os.environ:  # pragma: no branch
    import nest_asyncio  # pyright: ignore[reportMissingTypeStubs]

    nest_asyncio.apply()  # pyright: ignore[reportUnknownMemberType]
__all__ = ["Browser", "FullBrowser", "SimpleBrowser"]
