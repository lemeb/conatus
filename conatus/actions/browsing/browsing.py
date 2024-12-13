"""Pre-loaded browsing actions."""

from conatus.actions.actionv3 import action
from conatus.utils.browser import SimpleBrowser


def start_browser() -> SimpleBrowser:
    """Start a browser."""
    return SimpleBrowser(headless=False)


def goto_url(browser: SimpleBrowser, url: str) -> SimpleBrowser:
    """Go to a URL.

    Args:
        browser: The browser to use.
        url: The URL to go to.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.goto(url)


def close_browser(browser: SimpleBrowser) -> SimpleBrowser:
    """Close the browser.

    Args:
        browser: The browser to close.

    Returns:
        (SimpleBrowser): The browser
    """
    return browser.close()


BrowserStart = action(start_browser)
BrowserGoTo = action(goto_url)
BrowserClose = action(close_browser)
