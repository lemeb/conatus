"""Pre-loaded browsing actions."""

import time

from conatus._types import Existing
from conatus.actions.decorators import action
from conatus.utils.browser import SimpleBrowser
from conatus.utils.browser.dom.nodes import DOMNode
from conatus.utils.browser.page import (
    ExtendedMouseButton,
    MouseButton,
    ScrollDirection,
)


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


@action(force_update_on="browser")
def browser_goto(browser: SimpleBrowser, url: str) -> None:
    """Go to a URL.

    Ultimately, if you provide a URL that is invalid, the browser will
    throw an error.

    Args:
        browser: The browser to use.
        url: The URL to go to.
    """
    _ = browser.goto(url)


@action
def browser_close(browser: SimpleBrowser) -> None:
    """Close the browser.

    Args:
        browser: The browser to close.
    """
    _ = browser.close()


@action
def browser_get_page_title(browser: SimpleBrowser) -> str:
    """Get the title of the current page.

    Args:
        browser: The browser to use.

    Returns:
        (str): The title of the current page.
    """
    return browser.page_title


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_do_nothing(
    browser: SimpleBrowser, *, seconds: float | None = None
) -> None:
    """Do nothing.

    Args:
        browser: The browser to use.
        seconds: The number of seconds to wait.
    """
    if seconds is not None:
        time.sleep(seconds)
    _ = browser


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_click(
    browser: SimpleBrowser,
    x: float,
    y: float,
    *,
    button: ExtendedMouseButton = "left",
    click_count: int = 1,
) -> None:
    """Click on an element at a given position.

    Args:
        browser: The browser to use.
        x: The x coordinate of the element to click.
        y: The y coordinate of the element to click.
        button: The button to click on. Defaults to `"left"`.
        click_count: The number of clicks to perform. Defaults to `1`.
    """
    _ = browser.click(x, y, button=button, click_count=click_count)


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_click_node(browser: SimpleBrowser, node_id: int) -> None:
    """Click on a node.

    Args:
        browser: The browser to use.
        node_id: The id of the node to click on.
    """
    _ = browser.click_node(node_id)


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_mousedown(
    browser: SimpleBrowser,
    *,
    x: float | None = None,
    y: float | None = None,
    button: MouseButton = "left",
) -> None:
    """Mouse down on an element at a given position.

    Args:
        browser: The browser to use.
        x: The x coordinate of the element to click.
        y: The y coordinate of the element to click.
        button: The button to click on. Defaults to `"left"`.
    """
    _ = browser.mousedown(x, y, button)


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_mouseup(
    browser: SimpleBrowser,
    *,
    x: float | None = None,
    y: float | None = None,
    button: MouseButton = "left",
) -> None:
    """Mouse up on an element at a given position.

    Args:
        browser: The browser to use.
        x: The x coordinate of the element to click.
        y: The y coordinate of the element to click.
        button: The button to click on. Defaults to `"left"`.
    """
    _ = browser.mouseup(x, y, button)


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_mouse_move(
    browser: SimpleBrowser,
    x: float,
    y: float,
    *,
    wait_for_load: bool = True,
) -> None:
    """Move the mouse to a given position.

    Args:
        browser: The browser to use.
        x: The x coordinate of the element to click.
        y: The y coordinate of the element to click.
        wait_for_load: Whether to wait for the page to load. Defaults to `True`.
            If you consider the mouse move as an significant event, put
            `True`. If you consider the mouse move as a small event, put
            `False`.
    """
    _ = browser.mouse_move(x, y, wait_for_load=wait_for_load)


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_drag(
    browser: SimpleBrowser,
    path: list[tuple[float, float]],
    *,
    wait_for_load: bool = True,
) -> None:
    """Drag the mouse.

    Args:
        browser: The browser to use.
        path: The path to drag the mouse to.
        wait_for_load: Whether to wait for the page to load. Defaults to `True`.
            If you consider the drag as an significant event, put `True`. If
            you consider the drag as a small event, put `False`.
    """
    _ = browser.drag(path, wait_for_load=wait_for_load)


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_scroll(
    browser: SimpleBrowser,
    direction: ScrollDirection,
    *,
    magnitude_px: int | None = None,
    magnitude_relative: float | None = None,
    wait_for_load: bool = True,
) -> None:
    """Scroll the browser.

    Unless you know what you are doing, you should use the `magnitude_relative`
    argument.

    Args:
        browser: The browser to use.
        direction: The direction to scroll.
        magnitude_px: The magnitude to scroll.
        magnitude_relative: The magnitude to scroll relative to the current
            viewport size.
        wait_for_load: Whether to wait for the page to load. Defaults to `True`.
            If you consider the scroll as an significant event, put `True`. If
            you consider the scroll as a small event, put `False`.
    """
    _ = browser.scroll(
        direction,
        magnitude_px,
        magnitude_relative,
        wait_for_load=wait_for_load,
    )


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_scroll_precise(
    browser: SimpleBrowser,
    delta_x: float,
    delta_y: float,
    *,
    start_x: float | None = None,
    start_y: float | None = None,
    wait_for_load: bool = True,
) -> None:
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
    """
    _ = browser.scroll_precise(
        delta_x,
        delta_y,
        start_x=start_x,
        start_y=start_y,
        wait_for_load=wait_for_load,
    )


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_keypress(
    browser: SimpleBrowser,
    keys: list[str],
    *,
    duration: float = 0,
    wait_for_load: bool = True,
) -> None:
    """Press keys into the page.

    Args:
        browser: The browser to use.
        keys: The keys to press.
        duration: The duration to hold the key.
        wait_for_load: Whether to wait for the page to load. Defaults to `True`.
            If you consider the keypress as an significant event, put `True`. If
            you consider the keypress as a small event, put `False`.
    """
    _ = browser.keypress(keys, duration, wait_for_load=wait_for_load)


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_type(
    browser: SimpleBrowser,
    text: str,
    *,
    wait_for_load: bool = True,
) -> None:
    """Type text into the page.

    Args:
        browser: The browser to use.
        text: The text to type.
        wait_for_load: Whether to wait for the page to load. Defaults to `True`.
            If you consider the type as an significant event, put `True`. If
            you consider the type as a small event, put `False`.
    """
    _ = browser.type(text, wait_for_load=wait_for_load)


@action(force_update_on="browser")
def add_nodes_to_set(
    browser: SimpleBrowser,
    node_ids: set[int],
    existing_set: Existing[set[DOMNode]] | None = None,
) -> Existing[set[DOMNode]]:
    """Add nodes to a (potentially pre-existing) set.

    Args:
        browser: The browser to use.
        node_ids: The ids of the nodes to add.
        existing_set: The set to add the nodes to. If not provided, a new set
            will be created.

    Returns:
        (set[DOMNode]): The set of nodes.
    """
    existing_set_value = existing_set or set[DOMNode]()
    return existing_set_value | {
        browser.page.last_step.clickable_elements[node_id]
        for node_id in node_ids
    }


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_cursor_position(browser: SimpleBrowser) -> tuple[float, float]:
    """Get the cursor position.

    Args:
        browser: The browser to use.

    Returns:
        (tuple[float, float]): The cursor position.
    """
    return browser.current_mouse_position()
