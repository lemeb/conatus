"""Page module.

This module is used to manage a Playwright page. Think of a page as a tab in a
browser. This module is used in conjunction with the [`BrowserContext`](
context.md#conatus.utils.browser.context.BrowserContext) module. The
`BrowserContext` can have one or multiple pages which share the same context,
such as cookies, etc.

The `Page` module is used to manage a single page. It is used to navigate to
URLs, wait for the page to load, etc. Each time a navigation action occurs, a
new [`Step`][conatus.utils.browser.step.Step] is created.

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
    config.md#conatus.utils.browser.config.BrowserConfig) instance during
    instantiation of the page, not just the page configuration.
"""
# pyright: reportImportCycles=false, reportUninitializedInstanceVariable=false

import asyncio
import logging
import time
from typing import Any, Literal, TypeAlias, overload

from PIL import Image
from playwright.async_api import BrowserContext as PWBrowserContext
from playwright.async_api import CDPSession
from playwright.async_api import Page as PWPage

from conatus.utils.browser.config import BrowserConfig
from conatus.utils.browser.step import Step
from conatus.utils.run_async import run_async

logger = logging.getLogger("conatus")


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
    ) -> None:
        """Initialize the page.

        Args:
            bc: The browser context.
            config: The browser configuration.
        """
        self.pw_page = await bc.new_page()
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
    ) -> "Page":
        """Create a page in async mode.

        Args:
            bc: The browser context.
            config: The browser configuration.

        Returns:
            The `Page` object.
        """
        page = cls(async_init=True)
        await page._finish_init(bc, config)
        return page

    @overload
    def __init__(
        self,
        bc: PWBrowserContext,
        config: BrowserConfig,
        *,
        async_init: Literal[False] = False,
    ) -> None: ...

    @overload
    def __init__(
        self,
        bc: None = None,
        config: None = None,
        *,
        async_init: Literal[True] = True,
    ) -> None: ...

    def __init__(
        self,
        bc: PWBrowserContext | None = None,
        config: BrowserConfig | None = None,
        *,
        async_init: bool = False,
    ) -> None:
        """Initialize the page.

        # Init in sync or async context

        You can initialize the page in a sync or async context:

        ```python
        from conatus.utils.browser.page import Page
        from conatus.utils.browser.full import FullBrowser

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
            async_init: Whether this function is called in an async context.
                Users should not set this parameter. Defaults to False.

        Raises:
            ValueError: If `bc` or `config` are not provided if `async_init` is
                False.
        """
        if not async_init and (bc is not None and config is not None):
            run_async(self._finish_init(bc, config), loop=bc._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        elif not async_init and (bc is None or config is None):
            msg = "Either `bc` or `config` must be provided if called "
            msg += "without `async_init`."
            raise ValueError(msg)

    async def close_async(self) -> None:
        """Close the page in an async context.

        You should also read the documentation for [`close`
        ][conatus.utils.browser.page.Page.close].
        """
        await self.pw_page.close()

    def close(self) -> None:
        """Close the page.

        !!! warning
            Please try to ensure that, if you use this method, you also
            remove the page from the context's list of pages.

            ```python
            from conatus.utils.browser.full import FullBrowser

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
        """Waits for the page to load in an async context."""
        dom: dict[str, Any] = {}  # pyright: ignore[reportExplicitAny]
        dt = self.config.page.time_delta
        stable_time: float = 0.0
        iterations = int(self.config.page.soft_timeout // dt / 1000)
        timeout_sec = self.config.page.soft_timeout / 1000
        logger.info("Waiting for page to load...")
        logger.debug(
            f"Hard timeout: {self.config.page.hard_timeout}s; "
            f"Soft timeout: {self.config.page.soft_timeout}s; "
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
                stable_time += dt
            else:
                stable_time = 0
                logger.debug("DOM changed, resetting the clock...")

            if stable_time >= self.config.page.stability_threshold:
                break

            await asyncio.sleep(dt)
            dom = new_dom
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
        _ = await self.pw_page.goto(url, timeout=self.config.page.hard_timeout)
        await self.wait_for_load_async()
        self.last_step = await Step.init_async(self.pw_page, self.config)

    def goto(self, url: str) -> None:
        """Go to a URL.

        Args:
            url: The URL to go to.
        """
        run_async(self.goto_async(url), loop=self.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]

    async def click_async(self, x: float, y: float) -> None:
        """Click on an element in an async context.

        Args:
            x: The x coordinate to click on.
            y: The y coordinate to click on.
        """
        await self.pw_page.mouse.click(x, y)

    def click(self, x: float, y: float) -> None:
        """Click on an element.

        Args:
            x: The x coordinate to click on.
            y: The y coordinate to click on.
        """
        run_async(self.click_async(x, y), loop=self.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]

    async def scroll_async(
        self, direction: ScrollDirection, height: int | None = None
    ) -> None:
        """Scroll the page in an async context.

        Args:
            direction (str): The direction to scroll. Can be `up` or `down`;
                `left` or `right` are not supported yet.
            height: The height to scroll. Default is the viewport height.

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
        height = vp["height"] if height is None else height
        if direction == "up":
            await self.pw_page.mouse.wheel(delta_x=0, delta_y=-height)
        elif direction == "down":
            await self.pw_page.mouse.wheel(delta_x=0, delta_y=height)
        else:
            msg = f"Invalid direction: {direction}"
            logger.error(msg)
            raise ValueError(msg)
        await self.wait_for_load_async()
        self.last_step = await Step.init_async(self.pw_page, self.config)

    def scroll(
        self, direction: ScrollDirection, height: int | None = None
    ) -> None:
        """Scroll the page.

        Args:
            direction (str): The direction to scroll. Can be `up` or `down`;
                `left` or `right` are not supported yet.
            height: The height to scroll. Default is the viewport height.
        """
        run_async(self.scroll_async(direction, height), loop=self.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]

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
