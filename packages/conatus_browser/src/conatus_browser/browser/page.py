"""Page module.

This module is used to manage a Playwright page. Think of a page as a tab in a
browser. This module is used in conjunction with the [`BrowserContext`](
context.md#conatus_browser.browser.context.BrowserContext) module. The
`BrowserContext` can have one or multiple pages which share the same context,
such as cookies, etc.

The `Page` module is used to manage a single page. It is used to navigate to
URLs, wait for the page to load, etc. Each time a navigation action occurs, a
new [`Step`][conatus_browser.browser.step.Step] is created.

# Configuration

You can configure some parameters for the page:

* **Timeout settings**: Control how long you're comfortable waiting for the page
    to load.

  * `hard_timeout`: The hard timeout for the page, as encoded in Playwright.
        Default is 20000 ms (20 seconds).
  * `soft_timeout`: The soft timeout for the page, which is a looser
        constraint that we manage. Default is 10000 ms (10 seconds).
  * `time_delta`: The time delta at which we check for page stability.
        Default is 0.5 seconds.
  * `stability_threshold`: The threshold for page stability. We consider the
        page stable if the DOM hasn't changed for this amount of time.
        Default is 0.99 seconds.

!!! note
    You have to pass a full [`BrowserConfig`](
    config.md#conatus_browser.browser.config.BrowserConfig) instance during
    instantiation of the page, not just the page configuration.
"""
# pyright: reportImportCycles=false, reportUninitializedInstanceVariable=false
# ruff: noqa: PLR0904

import asyncio
import time
from typing import Any, Literal, TypeAlias, cast, overload

from conatus_common.logger import logger
from conatus_common.run_async import run_async
from PIL import Image
from playwright.async_api import BrowserContext as PWBrowserContext
from playwright.async_api import CDPSession
from playwright.async_api import Page as PWPage
from playwright.async_api import TimeoutError as PWTimeoutError

from conatus_browser.browser.config import BrowserConfig
from conatus_browser.browser.step import Step

MouseButton: TypeAlias = Literal["left", "right", "middle"]
"""Type for mouse buttons."""

ExtendedMouseButton: TypeAlias = Literal[
    "left", "right", "middle", "back", "forward"
]
"""Type for mouse buttons, with `back` and `forward`."""

# TODO(lemeb): Maybe worth it to move `artifacts` to `BrowserContext`?
# CTUS-10

# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53

ScrollDirection: TypeAlias = Literal["up", "down", "left", "right"]
"""Type for scroll directions."""


class Page:
    """Page module."""

    pw_page: PWPage
    """The Playwright page instance."""

    last_step: Step
    """The current step."""

    cdp_session: CDPSession
    """The Chrome Dev Protocol session."""

    config: BrowserConfig
    """The browser configuration."""

    bc: PWBrowserContext
    """The browser context."""

    mouse_position: tuple[float, float] | None
    """The current mouse position.

    !!! warning "Only recorded after actions"
        This is not updated in real-time. It is only updated when we take an
        action.
    """

    async def _finish_init(
        self,
        bc: PWBrowserContext,
        config: BrowserConfig,
        pw_page: PWPage | None = None,
    ) -> None:
        """Initialize the page.

        Args:
            bc: The browser context.
            config: The browser configuration.
            pw_page: The Playwright page instance. If provided, we will use
                this page instance instead of creating a new one.
        """
        self.pw_page = pw_page or await bc.new_page()
        self.cdp_session = await self.pw_page.context.new_cdp_session(
            self.pw_page
        )
        self.config = config
        self.last_step = await Step.init_async(self.pw_page, self.config)
        self.mouse_position = None
        self.bc = bc

    @classmethod
    async def init_async(
        cls,
        bc: PWBrowserContext,
        config: BrowserConfig,
        pw_page: PWPage | None = None,
    ) -> "Page":
        """Create a page in async mode.

        Args:
            bc: The browser context.
            config: The browser configuration.
            pw_page: The Playwright page instance. If provided, we will use
                this page instance instead of creating a new one.

        Returns:
            The `Page` object.
        """
        page = cls(async_init=True)
        await page._finish_init(bc, config, pw_page)
        return page

    @overload
    def __init__(
        self,
        bc: PWBrowserContext,
        config: BrowserConfig,
        pw_page: PWPage | None = None,
        *,
        async_init: Literal[False] = False,
    ) -> None: ...

    @overload
    def __init__(
        self,
        bc: None = None,
        config: None = None,
        pw_page: None = None,
        *,
        async_init: Literal[True] = True,
    ) -> None: ...

    def __init__(
        self,
        bc: PWBrowserContext | None = None,
        config: BrowserConfig | None = None,
        pw_page: PWPage | None = None,
        *,
        async_init: bool = False,
    ) -> None:
        """Initialize the page.

        # Init in sync or async context

        You can initialize the page in a sync or async context:

        ```python
        from conatus_browser.browser.page import Page
        from conatus_browser.browser.full import FullBrowser

        browser = FullBrowser(headless=True)
        context = browser.contexts[0]

        # Sync context
        page = Page(context, browser.config)

        # Async context
        # page = await Page.init_async(context, browser.config)
        ```

        Args:
            bc: The browser context.
            config: The browser configuration.
            pw_page: The Playwright page instance. If provided, we will use
                this page instance instead of creating a new one.
            async_init: Whether this function is called in an async context.
                Users should not set this parameter. Defaults to False.

        Raises:
            ValueError: If `bc` or `config` are not provided if `async_init` is
                False.
        """
        if not async_init and (bc is not None and config is not None):
            run_async(self._finish_init(bc, config, pw_page), loop=bc._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        elif not async_init and (bc is None or config is None):
            msg = "Either `bc` or `config` must be provided if called "
            msg += "without `async_init`."
            raise ValueError(msg)

    async def close_async(self) -> None:
        """Close the page in an async context.

        You should also read the documentation for [`close`
        ][conatus_browser.browser.page.Page.close].
        """
        await self.pw_page.close()

    def close(self) -> None:
        """Close the page.

        !!! warning
            Please try to ensure that, if you use this method, you also
            remove the page from the context's list of pages.

            ```python
            from conatus_browser.browser.full import FullBrowser

            browser = FullBrowser()
            context = browser.contexts[0]
            bad_page = context.pages[0]
            bad_page.close()
            # If you use this method manually, you should also remove the page
            context.pages.pop(0)
            ```
        """
        run_async(self.close_async(), loop=self.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]

    async def wait_for_load_async(
        self,
    ) -> None:
        """Waits for the page to load in an async context.

        Note that everything in this function is expressed in seconds.
        """
        dom: dict[str, Any] = {}  # pyright: ignore[reportExplicitAny]
        dt = self.config.page.time_delta
        stable_time: float = 0.0
        iterations = int(self.config.page.soft_timeout // dt)
        timeout_sec = self.config.page.soft_timeout
        logger.info("Waiting for page to load...")
        logger.debug(
            f"Hard timeout: {self.config.page.hard_timeout}s; "
            f"Soft timeout: {self.config.page.soft_timeout}s; "
            f"Hard timeout: {self.config.page.hard_timeout}s; "
            f"Stability threshold: {self.config.page.stability_threshold}s"
            f"Time delta: {dt * 1000}ms; "
            f"iterations: {iterations}"
        )
        start_time = time.time()
        for i in range(int(iterations)):  # pragma: no branch
            # We shouldn't really arrive at the last iteration, because
            # break should catch it before
            logger.debug(f"Checking for stability... {i}/{iterations}")
            time_elapsed_sec = time.time() - start_time
            if time_elapsed_sec > timeout_sec:
                logger.debug("Soft timeout reached.")
                break
            new_dom = await self.cdp_session.send(  # pyright: ignore[reportUnknownVariableType, reportUnknownMemberType]
                "DOMSnapshot.captureSnapshot",
                {
                    "computedStyles": [],
                    "includeDOMRects": True,
                    "includePaintOrder": True,
                },
            )
            if new_dom == dom:
                logger.debug(f"Page is stable, adding {dt}s to the clock...")
                stable_time += dt
            else:
                stable_time = 0
                logger.debug("DOM changed, resetting the clock...")

            if stable_time >= self.config.page.stability_threshold:
                logger.debug("Page is stable, breaking.")
                break

            await asyncio.sleep(dt)
            dom = cast("dict[str, Any]", new_dom)  # pyright: ignore[reportExplicitAny]
        logger.info("Loading complete.")

    def wait_for_load(self) -> None:
        """Wait for the page to load.

        Will throw `ValueError` if the CDP client is not initialized.
        """
        run_async(self.wait_for_load_async(), loop=self.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]

    async def goto_async(self, url: str) -> None:
        """Go to a URL in an async context.

        Args:
            url: The URL to go to.
        """
        _ = await self.pw_page.goto(
            url, timeout=self.config.page.hard_timeout * 1000
        )
        await self.wait_for_load_async()
        self.last_step = await Step.init_async(self.pw_page, self.config)

    def goto(self, url: str) -> None:
        """Go to a URL.

        Args:
            url: The URL to go to.
        """
        run_async(self.goto_async(url), loop=self.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]

    async def mouse_move_async(
        self,
        x: float,
        y: float,
        *,
        wait_for_load: bool = True,
    ) -> None:
        """Move the mouse to a position in an async context.

        Args:
            x: The x coordinate to move the mouse to.
            y: The y coordinate to move the mouse to.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the mouse
                move as part of a new step.
        """
        await self.pw_page.mouse.move(x, y)
        self.mouse_position = (x, y)
        if wait_for_load:
            await self.wait_for_load_async()
            self.last_step = await Step.init_async(self.pw_page, self.config)

    async def mouse_down_up_async(
        self,
        event: Literal["down", "up"],
        *,
        x: float | None = None,
        y: float | None = None,
        button: MouseButton = "left",
        wait_for_load: bool = True,
    ) -> None:
        """Mouse down or up on an element in an async context.

        Args:
            event: The event to perform. Can be `"down"` or `"up"`.
            x: The x coordinate to click on.
            y: The y coordinate to click on.
            button: The button to click on.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the mouse
                down or up event as part of a new step.

        Raises:
            ValueError: if `x` and `y` are not both provided.
        """
        if (x is None and y is not None) or (x is not None and y is None):
            msg = (
                "Both `x` and `y` must be provided, or neither."
                f" Instead, got x={x}, y={y}."
            )
            logger.error(msg)
            raise ValueError(msg)
        if x is not None and y is not None:
            await self.mouse_move_async(x, y, wait_for_load=False)
        if event == "down":
            await self.pw_page.mouse.down(button=button)
        elif event == "up":
            await self.pw_page.mouse.up(button=button)
        else:
            msg = f"Invalid event: {event}. Must be 'down' or 'up'."  # type: ignore[unreachable]
            logger.error(msg)  # pyright: ignore[reportUnreachable]
            raise ValueError(msg)
        if wait_for_load:
            await self.wait_for_load_async()
            self.last_step = await Step.init_async(self.pw_page, self.config)

    def mouse_down_up(
        self,
        event: Literal["down", "up"],
        *,
        x: float | None = None,
        y: float | None = None,
        button: MouseButton = "left",
        wait_for_load: bool = True,
    ) -> None:
        """Mouse down or up on an element.

        Args:
            event: The event to perform. Can be `"down"` or `"up"`.
            x: The x coordinate to click on.
            y: The y coordinate to click on.
            button: The button to click on.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the mouse
                down or up event as part of a new step.
        """
        run_async(
            self.mouse_down_up_async(
                event, x=x, y=y, button=button, wait_for_load=wait_for_load
            ),
            loop=self.pw_page._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    async def click_async(
        self,
        x: float,
        y: float,
        *,
        button: ExtendedMouseButton = "left",
        click_count: int = 1,
        wait_for_load: bool = True,
    ) -> None:
        """Click on an element in an async context.

        Args:
            x: The x coordinate to click on.
            y: The y coordinate to click on.
            button: The button to click on.
            click_count: The number of clicks to perform.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the mouse
                click as part of a new step.
        """
        logger.debug(f"Clicking at {x}, {y} with {button} button.")
        if button in {"back", "forward"}:
            button = cast("Literal['back', 'forward']", button)
            await self.mouse_move_async(x, y, wait_for_load=False)
            await self.back_forward_async(button)
        else:
            button = cast("MouseButton", button)
            try:
                logger.debug(
                    f"Waiting for a new page for"
                    f" {self.config.page.new_page_timeout}ms..."
                )
                async with self.bc.expect_page(
                    timeout=self.config.page.new_page_timeout * 1000
                ) as new_page_info:
                    await self.pw_page.mouse.click(
                        x, y, button=button, click_count=click_count
                    )
                new_page: PWPage = await new_page_info.value
                await new_page.wait_for_load_state()
                logger.debug("New page found, it will be added to the context.")
            except PWTimeoutError:
                logger.debug("No new page found.")

            self.mouse_position = (x, y)
            if wait_for_load:
                await self.wait_for_load_async()
                self.last_step = await Step.init_async(
                    self.pw_page, self.config
                )

    def click(
        self,
        x: float,
        y: float,
        *,
        button: ExtendedMouseButton = "left",
        click_count: int = 1,
        wait_for_load: bool = True,
    ) -> None:
        """Click on an element.

        Args:
            x: The x coordinate to click on.
            y: The y coordinate to click on.
            button: The button to click on.
            click_count: The number of clicks to perform.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the mouse
                click as part of a new step.
        """
        run_async(
            self.click_async(
                x,
                y,
                button=button,
                click_count=click_count,
                wait_for_load=wait_for_load,
            ),
            loop=self.pw_page._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    async def scroll_precise_async(
        self,
        delta_x: float,
        delta_y: float,
        *,
        start_x: float | None = None,
        start_y: float | None = None,
        wait_for_load: bool = True,
    ) -> None:
        """Scroll the page precisely in an async context.

        Args:
            delta_x: The x coordinate of the scroll distance.
            delta_y: The y coordinate of the scroll distance.
            start_x: The x coordinate to start scrolling from.
            start_y: The y coordinate to start scrolling from.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`.

        Raises:
            ValueError: if `start_x` and `start_y` are not both provided.
        """
        if start_x is not None and start_y is not None:
            await self.mouse_move_async(start_x, start_y, wait_for_load=False)
        elif start_x is not None or start_y is not None:
            msg = (
                "Either `start_x` and `start_y` "
                "must be provided, but not one of them."
            )
            logger.error(msg)
            raise ValueError(msg)
        logger.info(
            f"Scrolling from {self.mouse_position} by {delta_x} {delta_y}"
        )
        await self.pw_page.mouse.wheel(delta_x, delta_y)
        if wait_for_load:
            await self.wait_for_load_async()
            self.last_step = await Step.init_async(self.pw_page, self.config)

    def scroll_precise(
        self,
        delta_x: float,
        delta_y: float,
        *,
        start_x: float | None = None,
        start_y: float | None = None,
        wait_for_load: bool = True,
    ) -> None:
        """Scroll the page precisely.

        Args:
            start_x: The x coordinate to start scrolling from.
            start_y: The y coordinate to start scrolling from.
            delta_x: The x coordinate of the scroll distance.
            delta_y: The y coordinate of the scroll distance.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`.
        """
        run_async(
            self.scroll_precise_async(
                delta_x,
                delta_y,
                start_x=start_x,
                start_y=start_y,
                wait_for_load=wait_for_load,
            ),
            loop=self.pw_page._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    async def scroll_async(
        self,
        direction: ScrollDirection,
        magnitude_px: int | None = None,
        magnitude_relative: float | None = None,
        *,
        wait_for_load: bool = True,
    ) -> None:
        """Scroll the page in an async context.

        Args:
            direction (str): The direction to scroll. Can be `up` or `down`;
                `left` or `right` are not supported yet.
            magnitude_px: The magnitude to scroll. If `None`, scroll the
                entire page. If the number is positive, scroll down or right.
                If the number is negative, scroll up or left.
            magnitude_relative: The magnitude to scroll relative to the
                current viewport size. If `None`, scroll the entire page. If
                the number is positive, scroll down or right. If the number is
                negative, scroll up or left.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the scroll
                as part of a new step.

        Raises:
            ValueError: if the viewport size is None (should never happen.)
            ValueError: if the direction is invalid.
        """
        # Get real-time viewport size
        vp = self.pw_page.viewport_size
        if vp is None:  # pragma: no cover (this probably cannot be tested)
            msg = "Viewport size is None. Cannot scroll."
            logger.error(msg)
            raise ValueError(msg)
        height: int
        if magnitude_px is not None:
            height = magnitude_px
            if magnitude_relative is not None:
                msg = (
                    f"Cannot provide both `magnitude_px` ({magnitude_px}) "
                    f"and `magnitude_relative` ({magnitude_relative})."
                )
                logger.error(msg)
                raise ValueError(msg)
        elif magnitude_relative is not None:
            height = int(vp["height"] * magnitude_relative)
        else:
            height = vp["height"]
        if direction == "up":
            await self.pw_page.mouse.wheel(delta_x=0, delta_y=-height)
        elif direction == "down":
            await self.pw_page.mouse.wheel(delta_x=0, delta_y=height)
        elif direction == "left":
            await self.pw_page.mouse.wheel(delta_x=-height, delta_y=0)
        elif direction == "right":
            await self.pw_page.mouse.wheel(delta_x=height, delta_y=0)
        else:
            msg = f"Invalid direction: {direction}."  # type: ignore[unreachable]  # pyright: ignore[reportUnreachable]
            logger.error(msg)
            raise ValueError(msg)
        if wait_for_load:
            await self.wait_for_load_async()
            self.last_step = await Step.init_async(self.pw_page, self.config)

    def scroll(
        self,
        direction: ScrollDirection,
        height: int | None = None,
        *,
        wait_for_load: bool = True,
    ) -> None:
        """Scroll the page.

        Args:
            direction (str): The direction to scroll. Can be `up` or `down`;
                `left` or `right` are not supported yet.
            height: The height to scroll. Default is the viewport height.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the scroll
                as part of a new step.
        """
        run_async(
            self.scroll_async(direction, height, wait_for_load=wait_for_load),
            loop=self.pw_page._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    async def back_forward_async(
        self,
        direction: Literal["back", "forward"],
        *,
        wait_for_load: bool = True,
    ) -> None:
        """Go back or forward in the browser history in an async context.

        Args:
            direction: The direction to go. Can be `"back"` or `"forward"`.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the back or
                forward action as part of a new step.

        Raises:
            ValueError: if the direction is invalid.
        """
        if direction == "back":
            maybe_response = await self.pw_page.go_back()
        elif direction == "forward":
            maybe_response = await self.pw_page.go_forward()
        else:
            msg = f"Invalid direction: {direction}."  # type: ignore[unreachable]  # pyright: ignore[reportUnreachable]
            logger.error(msg)
            raise ValueError(msg)
        if maybe_response is not None and wait_for_load:
            await self.wait_for_load_async()
            self.last_step = await Step.init_async(self.pw_page, self.config)
        else:
            logger.warning(
                "Cannot go back: no previous page."
                if direction == "back"
                else "Cannot go forward: no next page."
            )

    def back_forward(
        self,
        direction: Literal["back", "forward"],
        *,
        wait_for_load: bool = True,
    ) -> None:
        """Go back or forward in the browser history.

        Args:
            direction: The direction to go. Can be `"back"` or `"forward"`.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the back or
                forward action as part of a new step.
        """
        run_async(
            self.back_forward_async(direction, wait_for_load=wait_for_load),
            loop=self.pw_page._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    async def drag_async(
        self, path: list[tuple[float, float]], *, wait_for_load: bool = True
    ) -> None:
        """Drag the mouse.

        Args:
            path: The path to drag the mouse to.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the drag
                action as part of a new step.
        """
        if len(path) == 0:
            logger.warning("Drag path is empty. Doing nothing.")
            return
        await self.mouse_down_up_async("down", wait_for_load=False)
        x, y = path[0]
        for i in range(len(path)):
            x, y = path[i]
            await self.mouse_move_async(x, y, wait_for_load=False)
        await self.mouse_down_up_async("up", x=x, y=y, wait_for_load=False)
        self.mouse_position = (x, y)
        if wait_for_load:
            await self.wait_for_load_async()
            self.last_step = await Step.init_async(self.pw_page, self.config)

    def drag(
        self, path: list[tuple[float, float]], *, wait_for_load: bool = True
    ) -> None:
        """Drag the mouse.

        Args:
            path: The path to drag the mouse to.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the drag
                action as part of a new step.
        """
        run_async(
            self.drag_async(path, wait_for_load=wait_for_load),
            loop=self.pw_page._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    async def type_async(
        self,
        text: str,
        *,
        wait_for_load: bool = True,
    ) -> None:
        """Type text into the page in an async context.

        Args:
            text: The text to type.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the type
                action as part of a new step.
        """
        await self.pw_page.keyboard.type(text)
        if wait_for_load:
            await self.wait_for_load_async()
            self.last_step = await Step.init_async(self.pw_page, self.config)

    def type(self, text: str, *, wait_for_load: bool = True) -> None:
        """Type text into the page.

        Args:
            text: The text to type.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the type
                action as part of a new step.
        """
        run_async(
            self.type_async(text, wait_for_load=wait_for_load),
            loop=self.pw_page._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    @staticmethod
    def _translate_key(keys: list[str]) -> str:
        """Translate a key to a Playwright key.

        Args:
            keys: The keys to translate.

        Returns:
            The translated key.

        Raises:
            ValueError: if the keys are empty.
            ValueError: if the keys are more than one.
        """
        if len(keys) > 1:
            msg = (
                "Only one key can be translated at a time. "
                f"Got {len(keys)} keys: {keys}."
            )
            logger.error(msg)
            raise ValueError(msg)
        key = keys[0]
        translations = {
            "space": " ",
            "enter": "Enter",
            "backspace": "Backspace",
            "tab": "Tab",
            "shift": "Shift",
            "control": "Control",
            "ctrl": "Control",
            "return": "Enter",
            "meta": "Meta",
            "command": "Meta",
            "cmd": "Meta",
            "alt": "Alt",
            "option": "Alt",
            "delete": "Delete",
            "esc": "Escape",
            "escape": "Escape",
            "up": "ArrowUp",
            "down": "ArrowDown",
            "left": "ArrowLeft",
            "right": "ArrowRight",
            "home": "Home",
            "end": "End",
            "pageup": "PageUp",
        }
        if key.lower() in translations:
            return translations[key.lower()]
        return key

    async def keypress_async(
        self,
        keys: list[str],
        duration: float = 0,
        *,
        wait_for_load: bool = True,
    ) -> None:
        """Press keys into the page in an async context.

        Args:
            keys: The keys to press.
            duration: The duration to hold the key.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the keypress
                action as part of a new step.
        """
        if len(keys) == 0:
            logger.warning("Keypress keys are empty. Doing nothing.")
            return
        new_key = self._translate_key(keys)
        await self.pw_page.keyboard.press(new_key, delay=duration)
        if wait_for_load:
            await self.wait_for_load_async()
            self.last_step = await Step.init_async(self.pw_page, self.config)

    def keypress(
        self,
        keys: list[str],
        duration: float = 0,
        *,
        wait_for_load: bool = True,
    ) -> None:
        """Press keys into the page.

        Args:
            keys: The keys to press.
            duration: The duration to hold the key.
            wait_for_load: Whether to wait for the page to load. Defaults to
                `True`. Put `False` if you want to don't consider the keypress
                action as part of a new step.
        """
        run_async(
            self.keypress_async(keys, duration, wait_for_load=wait_for_load),
            loop=self.pw_page._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    async def click_node_async(self, node_id: int) -> None:
        """Click on a node asynchronously.

        Args:
            node_id: The id of the node to click on.

        Raises:
            ValueError: if the node id is not found in the input click nodes.
        """
        if node_id not in self.last_step.input_click_nodes:
            msg = f"Node id {node_id} not found in input click nodes."
            logger.error(msg)
            raise ValueError(msg)
        node = self.last_step.input_click_nodes[node_id]
        center = node["node"].center
        logger.info(f"Clicking on node {node_id} at {center}.")
        if center is None:  # pragma: no cover
            msg = f"Node {node_id} has no center."
            logger.error(msg)
            raise ValueError(msg)
        await self.click_async(center[0], center[1], wait_for_load=True)

    def click_node(self, node_id: int) -> None:
        """Click on a node.

        Args:
            node_id: The id of the node to click on.
        """
        run_async(self.click_node_async(node_id), loop=self.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]

    @property
    def last_screenshot(self) -> Image.Image:
        """Get the last screenshot (of the last step)."""
        return self.last_step.artifacts.screenshot

    @property
    def title(self) -> str:
        """Get the current title of the page."""
        return run_async(self.pw_page.title(), loop=self.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]

    @property
    def url(self) -> str:
        """Get the current URL of the page."""
        return self.pw_page.url
