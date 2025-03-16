"""Pre-loaded browsing actions."""

from conatus.actions.decorators import action
from conatus.utils.browser import SimpleBrowser


@action
def browser_start(
    *, headless: bool = True, url: str | None = None
) -> SimpleBrowser:
    """Start a browser.

    Args:
        headless: Whether to run the browser in headless mode. Defaults to
            `True`.
        url: The URL to go to.

    Returns:
        (SimpleBrowser): The browser.
    """
    browser = SimpleBrowser(headless=headless)
    if url:
        browser = browser.goto(url)
    return browser


@action
def browser_start_visible() -> SimpleBrowser:  # pragma: no cover
    """Start a browser that is visible.

    Returns:
        (SimpleBrowser): The browser.
    """
    return SimpleBrowser(headless=False)


@action
def browser_goto(browser: SimpleBrowser, url: str) -> SimpleBrowser:
    """Go to a URL.

    Ultimately, if you provide a URL that is invalid, the browser will
    throw an error.

    Args:
        browser: The browser to use.
        url: The URL to go to.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.goto(url)


@action
def browser_close(browser: SimpleBrowser) -> SimpleBrowser:
    """Close the browser.

    Args:
        browser: The browser to close.

    Returns:
        (SimpleBrowser): The browser
    """
    return browser.close()


@action
def browser_get_page_title(browser: SimpleBrowser) -> str:
    """Get the title of the current page.

    Args:
        browser: The browser to use.

    Returns:
        (str): The title of the current page.
    """
    return browser.page_title
