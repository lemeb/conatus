"""Simple browser class.

This class encapsulates the [`FullBrowser`](
full.md#conatus_browser.browser.full.FullBrowser) class, but provides a
simpler interface for developers. In particular, this browser makes a few
assumptions:

* There's only one Playwright context in the browser. In other words, there's
  only one browser window.
* There's only one page open at any given time. If a new page is opened, it
  will replace the current page.

This class is meant to be used for simple browsing tasks, and exposes basic
functions:

* [`close`][conatus_browser.browser.simple.SimpleBrowser.close]:
    Close the browser.
* [`goto`][conatus_browser.browser.simple.SimpleBrowser.goto]: Go to a URL.
* [`scroll`][conatus_browser.browser.simple.SimpleBrowser.scroll]:
    Scroll the page with a given direction, magnitude, or both.
* [`scroll_precise`][conatus_browser.browser.simple.SimpleBrowser.scroll_precise]:
    Scroll the page precisely, meaning by giving two coordinates indicating
    the distance to scroll.
* [`click`][conatus_browser.browser.simple.SimpleBrowser.click]:
    Click on an element.
* [`mousedown`][conatus_browser.browser.simple.SimpleBrowser.mousedown]:
    Mouse down on an element.
* [`mouseup`][conatus_browser.browser.simple.SimpleBrowser.mouseup]:
    Mouse up on an element.
* [`back`][conatus_browser.browser.simple.SimpleBrowser.back]:
    Go back in the browser history.
* [`forward`][conatus_browser.browser.simple.SimpleBrowser.forward]:
    Go forward in the browser history.
* [`drag`][conatus_browser.browser.simple.SimpleBrowser.drag]:
    Drag the mouse.
* [`keypress`][conatus_browser.browser.simple.SimpleBrowser.keypress]:
    Press keys into the page.
* [`type`][conatus_browser.browser.simple.SimpleBrowser.type]:
    Type text into the page.

A few useful properties are also available:

* [`page_title`][conatus_browser.browser.simple.SimpleBrowser.page_title]:
    The title of the current page.
* [`page_url`][conatus_browser.browser.simple.SimpleBrowser.page_url]:
    The URL of the current page.
* [`last_screenshot`
    ][conatus_browser.browser.simple.SimpleBrowser.last_screenshot]:
    The latest screenshot (in PIL format).
* [`last_screenshot_b64`
    ][conatus_browser.browser.simple.SimpleBrowser.last_screenshot_b64]:
    The latest screenshot, encoded in base64.
* [`display_width`][conatus_browser.browser.simple.SimpleBrowser.display_width]:
    The display width of the browser.
* [`display_height`][conatus_browser.browser.simple.SimpleBrowser.display_height]:
    The display height of the browser.
* [`current_mouse_position`
    ][conatus_browser.browser.simple.SimpleBrowser.current_mouse_position]:
    The current mouse position.

"""
# ruff: noqa: PLR0904

# TODO(lemeb): Support popups from a root page in `SimpleBrowser`.
# CTUS-9

import sys

from conatus_common.io.file import FileWriter
from conatus_common.run_async import run_async
from PIL import Image

from conatus_browser.browser.config import BrowserConfig, BrowserConfigDict
from conatus_browser.browser.full import FullBrowser
from conatus_browser.browser.page import (
    ExtendedMouseButton,
    MouseButton,
    Page,
    ScrollDirection,
)
from conatus_browser.browser.post_processing.draw import (
    draw_boxes_async,
    undraw_boxes_async,
)
from conatus_browser.browser.step import Step

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]


class SimpleBrowser:
    """Simple browser class.

    Attributes:
        b: The full browser instance underneath the simple browser.
    """

    b: FullBrowser

    def __init__(
        self,
        *,
        config: BrowserConfigDict | None = None,
        headless: bool = True,
        writer: FileWriter | None = None,
    ) -> None:
        """Initialize the simple browser.

        Args:
            config: The configuration for the browser, browser contexts, and
                pages. See the [`FullBrowser`](
                full.md#conatus_browser.browser.full.FullBrowser) class for
                more information.
            headless: Whether to run the browser in headless mode.
            writer: The file writer that handles writing logs and outputs.
        """
        self.b = FullBrowser(
            headless=headless,
            config=BrowserConfig(config or {}),
            writer=writer,
        )

    def goto(self, url: str) -> Self:
        """Go to a URL.

        Args:
            url: The URL to go to.

        Returns:
            The current instance.
        """
        run_async(self.b.current_page.goto_async(url), loop=self.b.pw._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        return self

    def close(self) -> Self:
        """Close the browser.

        Returns:
            The current instance.
        """
        self.b.close()
        return self

    def mouse_move(
        self,
        x: float,
        y: float,
        *,
        wait_for_load: bool = True,
    ) -> Self:
        """Move the mouse to a given position.

        Args:
            x: The x coordinate to move the mouse to.
            y: The y coordinate to move the mouse to.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the mouse
                move as part of a new
                [`Step`][conatus_browser.browser.step.Step].

        Returns:
            The current instance.
        """
        run_async(
            self.page.mouse_move_async(x, y, wait_for_load=wait_for_load),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    def click(
        self,
        x: float,
        y: float,
        *,
        button: ExtendedMouseButton = "left",
        click_count: int = 1,
        wait_for_load: bool = True,
    ) -> Self:
        """Click on an element at a given position.

        Can also be used to go back or forward in the browser history, by
        providing `button` as `"back"` or `"forward"`. `x` and `y` will be
        used to move the mouse.

        Args:
            x: The x coordinate of the element to click.
            y: The y coordinate of the element to click.
            button: The button to click on. Defaults to `"left"`.
            click_count: The number of clicks to perform. Defaults to `1`.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the mouse
                click as part of a new step.

        Returns:
            The current instance.
        """
        run_async(
            self.page.click_async(
                x,
                y,
                button=button,
                click_count=click_count,
                wait_for_load=wait_for_load,
            ),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    def click_node(self, node_id: int) -> Self:
        """Click on a node.

        Args:
            node_id: The id of the node to click on.

        Returns:
            The current instance.
        """
        run_async(
            self.page.click_node_async(node_id),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    def mousedown(
        self,
        x: float | None = None,
        y: float | None = None,
        button: MouseButton = "left",
        *,
        wait_for_load: bool = True,
    ) -> Self:
        """Mouse down on an element at a given position.

        Args:
            x: The x coordinate of the element to click.
            y: The y coordinate of the element to click.
            button: The button to click on. Defaults to `"left"`.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the mouse
                down or up event as part of a new step.

        Returns:
            The current instance.
        """
        run_async(
            self.page.mouse_down_up_async(
                "down", x=x, y=y, button=button, wait_for_load=wait_for_load
            ),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    def mouseup(
        self,
        x: float | None = None,
        y: float | None = None,
        button: MouseButton = "left",
        *,
        wait_for_load: bool = True,
    ) -> Self:
        """Mouse up on an element at a given position.

        Args:
            x: The x coordinate of the element to click.
            y: The y coordinate of the element to click.
            button: The button to click on. Defaults to `"left"`.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the mouse
                down or up event as part of a new step.

        Returns:
            The current instance.
        """
        run_async(
            self.page.mouse_down_up_async(
                "up", x=x, y=y, button=button, wait_for_load=wait_for_load
            ),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    def back(
        self,
        *,
        wait_for_load: bool = True,
    ) -> Self:
        """Go back in the browser history.

        Args:
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the back
                action as part of a new step.

        Returns:
            The current instance.
        """
        run_async(
            self.page.back_forward_async("back", wait_for_load=wait_for_load),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    def forward(
        self,
        *,
        wait_for_load: bool = True,
    ) -> Self:
        """Go forward in the browser history.

        Args:
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the forward
                action as part of a new step.

        Returns:
            The current instance.
        """
        run_async(
            self.page.back_forward_async(
                "forward", wait_for_load=wait_for_load
            ),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    def drag(
        self,
        path: list[tuple[float, float]],
        *,
        wait_for_load: bool = True,
    ) -> Self:
        """Drag the mouse.

        Args:
            path: The path to drag the mouse to.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the drag
                action as part of a new step.

        Returns:
            The current instance.
        """
        run_async(
            self.page.drag_async(path, wait_for_load=wait_for_load),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    def scroll(
        self,
        direction: ScrollDirection,
        magnitude_px: int | None = None,
        magnitude_relative: float | None = None,
        *,
        wait_for_load: bool = True,
    ) -> Self:
        """Scroll the page.

        Args:
            direction: The direction to scroll.
            magnitude_px: The magnitude to scroll. If `None`, scroll the
                entire page. If the number is positive, scroll down or right.
                If the number is negative, scroll up or left.
            magnitude_relative: The magnitude to scroll relative to the
                current viewport size. If `None`, scroll the entire page. If
                the number is positive, scroll down or right. If the number is
                negative, scroll up or left.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`.

        Returns:
            The current instance.
        """
        run_async(
            self.page.scroll_async(
                direction,
                magnitude_px,
                magnitude_relative,
                wait_for_load=wait_for_load,
            ),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    def scroll_precise(
        self,
        delta_x: float,
        delta_y: float,
        *,
        start_x: float | None = None,
        start_y: float | None = None,
        wait_for_load: bool = True,
    ) -> Self:
        """Scroll the page precisely.

        Args:
            delta_x: The x coordinate of the scroll distance.
            delta_y: The y coordinate of the scroll distance.
            start_x: The x coordinate to start scrolling from.
            start_y: The y coordinate to start scrolling from.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`.

        Returns:
            The current instance.
        """
        run_async(
            self.page.scroll_precise_async(
                delta_x,
                delta_y,
                start_x=start_x,
                start_y=start_y,
                wait_for_load=wait_for_load,
            ),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    def keypress(
        self,
        keys: list[str],
        duration: float = 0,
        *,
        wait_for_load: bool = True,
    ) -> Self:
        """Press keys into the page.

        Args:
            keys: The keys to press.
            duration: The duration to hold the key.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the keypress
                action as part of a new step.

        Returns:
            The current instance.
        """
        run_async(
            self.page.keypress_async(
                keys, duration, wait_for_load=wait_for_load
            ),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    def type(
        self,
        text: str,
        *,
        wait_for_load: bool = True,
    ) -> Self:
        """Type text into the page.

        Args:
            text: The text to type.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the type
                action as part of a new step.

        Returns:
            The current instance.
        """
        run_async(
            self.page.type_async(text, wait_for_load=wait_for_load),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )
        return self

    @property
    def page(self) -> Page:
        """The current page."""
        return self.b.current_page

    @property
    def step(self) -> Step:
        """The current step."""
        return self.page.last_step

    @property
    def page_title(self) -> str:
        """The title of the current page."""
        return self.step.page_title

    @property
    def page_url(self) -> str:
        """The URL of the current page."""
        return self.step.page_url

    def page_html(self) -> str:
        """The current page's fully-rendered HTML (after JavaScript).

        Returns:
            (str): The rendered HTML of the current page.
        """
        return run_async(
            self.page.pw_page.content(),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    @property
    def last_screenshot(self) -> Image.Image:
        """The latest screenshot."""
        return self.step.artifacts.screenshot

    @property
    def last_screenshot_b64(self) -> str:
        """The latest screenshot, encoded in base64."""
        return self.step.artifacts.screenshot_b64

    def llm_image_repr(self) -> tuple[str, str]:
        """The representation of the current page for the LLM.

        Returns:
            (str): The text caption.
            (str): The image data, encoded in base64.
        """
        return (
            (f"SimpleBrowser(url={self.page_url}, title='{self.page_title}')"),
            self.step.artifacts.screenshot_b64,
        )

    @property
    def display_width(self) -> int | None:
        """The display width of the browser.

        Returns:
            The display width of the browser, or `None` if the viewport size
            is not set.
        """
        viewport_size = self.page.pw_page.viewport_size
        if viewport_size is None:  # pragma: no cover
            return None
        return viewport_size["width"]

    @property
    def display_height(self) -> int | None:
        """The display height of the browser.

        Returns:
            The display height of the browser, or `None` if the viewport size
            is not set.
        """
        viewport_size = self.page.pw_page.viewport_size
        if viewport_size is None:  # pragma: no cover
            return None
        return viewport_size["height"]

    def current_mouse_position(self) -> tuple[float, float]:
        """The current mouse position.

        Returns:
            (float): The x coordinate of the mouse.
            (float): The y coordinate of the mouse.
        """
        return self.page.mouse_position or (0, 0)

    def draw_boxes(self) -> None:
        """Draw the boxes on the page."""
        run_async(
            draw_boxes_async(self.page),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    def undraw_boxes(self) -> None:
        """Undraw the boxes on the page."""
        run_async(
            undraw_boxes_async(self.page),
            loop=self.b.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    # TODO(lemeb): Add more properties to retrieve current step and step
    # artifacts. And then modify the docstrings that aren't up-to-date (like
    # browser.post_processing.draw)
    # CTUS-31
