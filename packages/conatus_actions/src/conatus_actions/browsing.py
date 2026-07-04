"""Pre-loaded browsing actions."""

import time
from logging import Logger, getLogger

from bs4 import BeautifulSoup
from conatus_browser.browser import SimpleBrowser
from conatus_browser.browser.dom.nodes import DOMNode
from conatus_browser.browser.page import (
    ExtendedMouseButton,
    MouseButton,
    ScrollDirection,
)
from conatus_common._types import Existing
from toolslurp.decorators import action

from conatus_actions.html_helpers import HTML

logger: Logger = getLogger("conatus")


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
) -> None:
    """Move the mouse to a given position.

    Args:
        browser: The browser to use.
        x: The x coordinate of the element to click.
        y: The y coordinate of the element to click.
    """
    _ = browser.mouse_move(x, y, wait_for_load=True)


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_drag(
    browser: SimpleBrowser,
    path: list[tuple[float, float]],
) -> None:
    """Drag the mouse.

    Args:
        browser: The browser to use.
        path: The path to drag the mouse to.
    """
    _ = browser.drag(path, wait_for_load=True)


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_scroll(
    browser: SimpleBrowser,
    direction: ScrollDirection,
    *,
    magnitude_px: int | None = None,
    magnitude_relative: float | None = None,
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
    """
    _ = browser.scroll(
        direction,
        magnitude_px,
        magnitude_relative,
        wait_for_load=True,
    )


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_scroll_precise(
    browser: SimpleBrowser,
    delta_x: float,
    delta_y: float,
    *,
    start_x: float | None = None,
    start_y: float | None = None,
) -> None:
    """Scroll the browser precisely.

    Args:
        browser: The browser to use.
        delta_x: The x coordinate of the scroll distance.
        delta_y: The y coordinate of the scroll distance.
        start_x: The x coordinate to start scrolling from.
        start_y: The y coordinate to start scrolling from.
    """
    _ = browser.scroll_precise(
        delta_x,
        delta_y,
        start_x=start_x,
        start_y=start_y,
        wait_for_load=True,
    )


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_keypress(
    browser: SimpleBrowser,
    keys: list[str],
    *,
    duration: float = 0,
) -> None:
    """Press keys into the page.

    Args:
        browser: The browser to use.
        keys: The keys to press.
        duration: The duration to hold the key.
    """
    _ = browser.keypress(keys, duration, wait_for_load=True)


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_type(
    browser: SimpleBrowser,
    text: str,
) -> None:
    """Type text into the page.

    Args:
        browser: The browser to use.
        text: The text to type.
    """
    _ = browser.type(text, wait_for_load=True)


@action(force_update_on="browser")
def add_nodes_to_set(
    browser: SimpleBrowser,
    node_ids: set[int],
    existing_set: Existing[set[DOMNode]] | None = None,
) -> Existing[set[DOMNode]]:
    """Add nodes to a (potentially pre-existing) set.

    Ids that aren't currently clickable on the page are silently skipped rather
    than raising.

    Args:
        browser: The browser to use.
        node_ids: The ids of the nodes to add.
        existing_set: The set to add the nodes to. If not provided, a new set
            will be created.

    Returns:
        (set[DOMNode]): The set of nodes.
    """
    existing_set_value = existing_set or set[DOMNode]()
    clickable = browser.page.last_step.clickable_elements
    # Skip ids that aren't currently clickable rather than raising KeyError:
    # the model occasionally references a stale/out-of-range id, and dropping it
    # is far more useful to an agent loop than crashing the whole step.
    dropped = [node_id for node_id in node_ids if node_id not in clickable]
    if dropped:
        logger.debug("add_nodes_to_set: dropping non-clickable ids %s", dropped)
    return existing_set_value | {
        clickable[node_id] for node_id in node_ids if node_id in clickable
    }


def _clickable_node_row(node_id: int, node: DOMNode) -> str:
    """Render one clickable node as `[id] <tag> 'text' · key=val`.

    Args:
        node_id: The clickable-element id of the node.
        node: The node to render.

    Returns:
        The one-line rendering of the node.
    """
    text = " ".join(node.inner_text.split())[:80]
    dumped: dict[str, object] = node.identifying_attributes.model_dump(
        exclude_none=True
    )
    # Drop the (often long, low-signal) class attribute. The key is `class_name`
    # because DOMNodeAttributes aliases `class` -> `class_name`; the old
    # `class_` filter was dead and let classes leak into the table.
    attrs = " ".join(
        f"{k}={v}" for k, v in dumped.items() if k != "class_name" and v
    )[:90]
    suffix = f" · {attrs}" if attrs else ""
    return f"[{node_id}] <{node.node_name}> {text!r}{suffix}"


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def list_clickable_nodes(
    browser: SimpleBrowser, min_text_length: int = 0
) -> str:
    """List the current page's clickable nodes as a readable text table.

    Gives the model a reliable handle on what it can click. Each row is
    `[id] <tag> 'text' · key=val`, where `id` is exactly the id accepted by
    [`add_nodes_to_set`][conatus_actions.browsing.add_nodes_to_set]
    and [`browser_click_node`
    ][conatus_actions.browsing.browser_click_node]. Reading these ids
    off this table is more reliable than reading the numbers off the screenshot.

    Args:
        browser: The browser whose current page to inspect.
        min_text_length: If greater than 0, omit nodes whose visible text is
            shorter than this -- a generic way to hide icon-only / chrome links.
            Defaults to 0, which lists every clickable node.

    Returns:
        (str): A newline-separated table of clickable nodes, or a notice if
            none qualify.
    """
    clickable = browser.page.last_step.clickable_elements
    rows = [
        _clickable_node_row(node_id, node)
        for node_id, node in sorted(clickable.items())
        if len(" ".join(node.inner_text.split())) >= min_text_length
    ]
    if not rows:
        return "(no clickable nodes detected on the current page)"
    header = f"{len(rows)} clickable nodes (ids match add_nodes_to_set):"
    return header + "\n" + "\n".join(rows)


@action(force_update_on="browser")
def browser_page_html(browser: SimpleBrowser) -> HTML:
    """Grab the browser's fully-rendered HTML as a parseable object.

    Args:
        browser: The browser whose current page to capture.

    Returns:
        (HTML): The rendered page.
    """
    return HTML(
        soup=BeautifulSoup(browser.page_html(), "html.parser"),
        url=browser.page_url,
    )


@action(passive=True)
def inspect_at(browser: SimpleBrowser, x: float, y: float) -> str:
    """Describe the DOM element at screen point (x, y).

    Like a dev-tools inspector: uses the page's already-detected nodes (no extra
    CDP round-trip) to find the smallest (most specific) node whose bounding box
    covers the point. Handy for turning "the thing at this spot on the
    screenshot" into a concrete element.

    This action is passive: it exists to inform the model mid-run, so it is
    excluded from recorded recipes and the compiled, model-free code.

    Args:
        browser: The browser whose current page to inspect.
        x: Horizontal screen coordinate (pixels).
        y: Vertical screen coordinate (pixels).

    Returns:
        (str): A one-line description (tag, visible text, identifying
            attributes) of the element at that point, or a notice if none
            covers it.
    """
    # TODO(lemeb): When elements overlap, this returns only the smallest node.
    # An improvement would be to return every node covering the point.
    # CTUS-79
    best: tuple[float, DOMNode] | None = None
    for node in browser.page.last_step.nodes:
        if node.bounds is None:
            continue
        bx, by, bw, bh = node.bounds
        area = bw * bh
        if area <= 0 or not (bx <= x <= bx + bw and by <= y <= by + bh):
            continue
        if best is None or area < best[0]:
            best = (area, node)
    if best is None:
        return f"(no DOM node found at ({x:.0f}, {y:.0f}))"
    node = best[1]
    text = " ".join(node.inner_text.split())[:80]
    dumped: dict[str, object] = node.identifying_attributes.model_dump(
        exclude_none=True
    )
    attrs = " ".join(f"{k}={v}" for k, v in dumped.items() if v)[:110]
    suffix = f" · {attrs}" if attrs else ""
    return f"<{node.node_name}> at ({x:.0f},{y:.0f}): text={text!r}{suffix}"


@action(hide_if_computer_use_mode=True, force_update_on="browser")
def browser_cursor_position(browser: SimpleBrowser) -> tuple[float, float]:
    """Get the cursor position.

    Args:
        browser: The browser to use.

    Returns:
        (tuple[float, float]): The cursor position.
    """
    return browser.current_mouse_position()
