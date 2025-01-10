"""Pre-loaded browsing actions."""

from conatus.actions.action import action
from conatus.utils.browser import SimpleBrowser


def start_browser(*, headless: bool = True) -> SimpleBrowser:
    """Start a browser.

    Args:
        headless: Whether to run the browser in headless mode. Defaults to
            `True`.

    Returns:
        (SimpleBrowser): The browser.
    """
    return SimpleBrowser(headless=headless)


def start_browser_visible() -> SimpleBrowser:  # pragma: no cover
    """Start a browser that is visible.

    Returns:
        (SimpleBrowser): The browser.
    """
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


browser_start = action(start_browser)
browser_goto = action(goto_url)
browser_close = action(close_browser)
browser_start_visible = action(start_browser_visible)
