"""Pre-loaded browsing actions."""

import time

from conatus.actions.action import Action
from conatus.actions.decorators import action
from conatus.utils.browser import SimpleBrowser
from conatus.utils.browser.page import MouseButton, ScrollDirection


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


class BrowserDoNothing(Action):
    """Do nothing."""

    passive: bool = True
    hide_if_computer_use_mode: bool = True

    @Action.function
    def browser_do_nothing(
        self, browser: SimpleBrowser, *, seconds: float | None = None
    ) -> None:
        """Do nothing.

        Args:
            browser: The browser to use.
            seconds: The number of seconds to wait.
        """
        if seconds is not None:
            time.sleep(seconds)
        self.force_variable_update(browser)


browser_do_nothing = BrowserDoNothing(direct_execute=False)
"""Alias for [`BrowserDoNothing`
][conatus.actions.preloaded.browsing.BrowserDoNothing].
"""


@action(hide_if_computer_use_mode=True)
def browser_click(
    browser: SimpleBrowser,
    x: float,
    y: float,
    *,
    button: MouseButton = "left",
    click_count: int = 1,
) -> SimpleBrowser:
    """Click on an element at a given position.

    Args:
        browser: The browser to use.
        x: The x coordinate of the element to click.
        y: The y coordinate of the element to click.
        button: The button to click on. Defaults to `"left"`.
        click_count: The number of clicks to perform. Defaults to `1`.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.click(x, y, button=button, click_count=click_count)


@action(hide_if_computer_use_mode=True)
def browser_click_node(browser: SimpleBrowser, node_id: int) -> SimpleBrowser:
    """Click on a node.

    Args:
        browser: The browser to use.
        node_id: The id of the node to click on.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.click_node(node_id)


@action(hide_if_computer_use_mode=True)
def browser_mousedown(
    browser: SimpleBrowser,
    *,
    x: float | None = None,
    y: float | None = None,
    button: MouseButton = "left",
) -> SimpleBrowser:
    """Mouse down on an element at a given position.

    Args:
        browser: The browser to use.
        x: The x coordinate of the element to click.
        y: The y coordinate of the element to click.
        button: The button to click on. Defaults to `"left"`.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.mousedown(x, y, button)


@action(hide_if_computer_use_mode=True)
def browser_mouseup(
    browser: SimpleBrowser,
    *,
    x: float | None = None,
    y: float | None = None,
    button: MouseButton = "left",
) -> SimpleBrowser:
    """Mouse up on an element at a given position.

    Args:
        browser: The browser to use.
        x: The x coordinate of the element to click.
        y: The y coordinate of the element to click.
        button: The button to click on. Defaults to `"left"`.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.mouseup(x, y, button)


@action(hide_if_computer_use_mode=True)
def browser_mouse_move(
    browser: SimpleBrowser,
    x: float,
    y: float,
    *,
    wait_for_load: bool = True,
) -> SimpleBrowser:
    """Move the mouse to a given position.

    Args:
        browser: The browser to use.
        x: The x coordinate of the element to click.
        y: The y coordinate of the element to click.
        wait_for_load: Whether to wait for the page to load. Defaults to `True`.
            If you consider the mouse move as an significant event, put
            `True`. If you consider the mouse move as a small event, put
            `False`.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.mouse_move(x, y, wait_for_load=wait_for_load)


@action(hide_if_computer_use_mode=True)
def browser_drag(
    browser: SimpleBrowser,
    path: list[tuple[float, float]],
    *,
    wait_for_load: bool = True,
) -> SimpleBrowser:
    """Drag the mouse.

    Args:
        browser: The browser to use.
        path: The path to drag the mouse to.
        wait_for_load: Whether to wait for the page to load. Defaults to `True`.
            If you consider the drag as an significant event, put `True`. If
            you consider the drag as a small event, put `False`.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.drag(path, wait_for_load=wait_for_load)


@action(hide_if_computer_use_mode=True)
def browser_scroll(
    browser: SimpleBrowser,
    direction: ScrollDirection,
    *,
    magnitude_px: int | None = None,
    magnitude_relative: float | None = None,
) -> SimpleBrowser:
    """Scroll the browser.

    Args:
        browser: The browser to use.
        direction: The direction to scroll.
        magnitude_px: The magnitude to scroll.
        magnitude_relative: The magnitude to scroll relative to the current
            viewport size.
        wait_for_load: Whether to wait for the page to load. Defaults to `True`.
            If you consider the scroll as an significant event, put `True`. If
            you consider the scroll as a small event, put `False`.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.scroll(
        direction,
        magnitude_px,
        magnitude_relative,
        wait_for_load=True,
    )


@action(hide_if_computer_use_mode=True)
def browser_scroll_precise(
    browser: SimpleBrowser,
    delta_x: float,
    delta_y: float,
    *,
    start_x: float | None = None,
    start_y: float | None = None,
) -> SimpleBrowser:
    """Scroll the browser precisely.

    Args:
        browser: The browser to use.
        delta_x: The x coordinate of the scroll distance.
        delta_y: The y coordinate of the scroll distance.
        start_x: The x coordinate to start scrolling from.
        start_y: The y coordinate to start scrolling from.
        wait_for_load: Whether to wait for the page to load. Defaults to `True`.
            If you consider the scroll as an significant event, put `True`. If
            you consider the scroll as a small event, put `False`.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.scroll_precise(
        delta_x,
        delta_y,
        start_x=start_x,
        start_y=start_y,
        wait_for_load=True,
    )


@action(hide_if_computer_use_mode=True)
def browser_keypress(
    browser: SimpleBrowser,
    keys: list[str],
    *,
    duration: float = 0,
    wait_for_load: bool = True,
) -> SimpleBrowser:
    """Press keys into the page.

    Args:
        browser: The browser to use.
        keys: The keys to press.
        duration: The duration to hold the key.
        wait_for_load: Whether to wait for the page to load. Defaults to `True`.
            If you consider the keypress as an significant event, put `True`. If
            you consider the keypress as a small event, put `False`.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.keypress(keys, duration, wait_for_load=wait_for_load)


@action(hide_if_computer_use_mode=True)
def browser_type(
    browser: SimpleBrowser,
    text: str,
    *,
    wait_for_load: bool = True,
) -> SimpleBrowser:
    """Type text into the page.

    Args:
        browser: The browser to use.
        text: The text to type.
        wait_for_load: Whether to wait for the page to load. Defaults to `True`.
            If you consider the type as an significant event, put `True`. If
            you consider the type as a small event, put `False`.

    Returns:
        (SimpleBrowser): The browser.
    """
    return browser.type(text, wait_for_load=wait_for_load)
