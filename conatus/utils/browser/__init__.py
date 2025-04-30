"""Package for browser utilities."""

import os

from conatus.utils.browser.full import FullBrowser
from conatus.utils.browser.simple import SimpleBrowser
from conatus.utils.browser.simple import SimpleBrowser as Browser

if "PYTEST_CURRENT_TEST" not in os.environ:  # pragma: no branch
    import nest_asyncio  # pyright: ignore[reportMissingTypeStubs]

    nest_asyncio.apply()  # pyright: ignore[reportUnknownMemberType]
__all__ = ["Browser", "FullBrowser", "SimpleBrowser"]
