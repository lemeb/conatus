"""Package for browser utilities."""

import nest_asyncio  # pyright: ignore[reportMissingTypeStubs]

from conatus.utils.browser.full import FullBrowser
from conatus.utils.browser.simple import SimpleBrowser
from conatus.utils.browser.simple import SimpleBrowser as Browser

nest_asyncio.apply()  # pyright: ignore[reportUnknownMemberType]
__all__ = ["Browser", "FullBrowser", "SimpleBrowser"]
