"""Package for browser utilities."""

from conatus.utils.browser.full import FullBrowser
from conatus.utils.browser.simple import SimpleBrowser
from conatus.utils.browser.simple import SimpleBrowser as Browser

__all__ = ["Browser", "FullBrowser", "SimpleBrowser"]
