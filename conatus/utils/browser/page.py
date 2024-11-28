"""Page module.

This module is used to manage a Playwright page. Think of a page as a tab in a
browser. This module is used in conjunction with the [`BrowserContext`](
context.md#conatus.utils.browser.context.BrowserContext) module. The
`BrowserContext` can have one or multiple pages which share the same context,
such as cookies, etc.

The `Page` module is used to manage a single page. It is used to navigate to
URLs, wait for the page to load, etc. Each time a navigation action occurs, a
new [`Step`](step.md#conatus.utils.browser.step.Step) is created.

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
"""
# pyright: reportImportCycles=false

import logging
import time
from typing import Any, ClassVar

from PIL import Image
from playwright.sync_api._generated import (
    BrowserContext as PWBrowserContext,
)
from playwright.sync_api._generated import (
    CDPSession,
)
from playwright.sync_api._generated import (
    Page as PWPage,
)
from pydantic import BaseModel, ConfigDict

from conatus.utils.browser.config import BrowserConfig
from conatus.utils.browser.step import Step

logger = logging.getLogger("conatus")


# TODO(lemeb): Maybe worth it to move `artifacts` to `BrowserContext`?
# CTUS-10
class Page(BaseModel):
    """Page module.

    Attributes:
        pw_page: The Playwright page instance.
        last_step: The current step.
        cdp_session: The CDP session.
        config: The browser configuration.
    """

    model_config: ClassVar[ConfigDict] = ConfigDict(
        arbitrary_types_allowed=True
    )
    pw_page: PWPage
    last_step: Step
    cdp_session: CDPSession
    config: BrowserConfig

    def __init__(
        self,
        bc: PWBrowserContext,
        config: BrowserConfig,
    ) -> None:
        """Initialize the page."""
        pw_page = bc.new_page()
        cdp_session = pw_page.context.new_cdp_session(pw_page)
        data: dict[str, PWPage | CDPSession | Step | BrowserConfig] = {}
        data["pw_page"] = pw_page
        data["cdp_session"] = cdp_session
        data["last_step"] = Step(pw_page, config)
        data["config"] = config
        super().__init__(**data)

    def close(self) -> None:
        """Close the page.

        Note: Please try to ensure that, if you use this method, you
        also remove the page from the context's list of pages.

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
        self.pw_page.close()

    def wait_for_load(
        self,
    ) -> None:
        """Waits for the page to load.

        Will throw `ValueError` if the CDP client is not initialized.
        """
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
            new_dom = self.cdp_session.send(  # pyright: ignore[reportUnknownVariableType, reportUnknownMemberType]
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

            time.sleep(dt)
            dom = new_dom
        logger.info("Loading complete.")

    def goto(self, url: str) -> None:
        """Go to a URL.

        Args:
            url: The URL to go to.
        """
        _ = self.pw_page.goto(url, timeout=self.config.page.hard_timeout)
        self.wait_for_load()
        self.last_step = Step(self.pw_page, self.config)

    def scroll(self, direction: str, height: int | None = None) -> None:
        """Scroll the page.

        Args:
            direction: The direction to scroll. Can be `up`, `down`, `left`, or
                `right`.
            height: The height to scroll. Default is the viewport height.

        Raises:
            ValueError: if the viewport size is None (should never happen.)
        """
        # Get real-time viewport size
        vp = self.pw_page.viewport_size
        if vp is None:  # pragma: no cover (this probably cannot be tested)
            msg = "Viewport size is None. Cannot scroll."
            logger.error(msg)
            raise ValueError(msg)
        height = vp["height"] if height is None else height
        if direction == "up":
            self.pw_page.mouse.wheel(delta_x=0, delta_y=-height)
        elif direction == "down":
            self.pw_page.mouse.wheel(delta_x=0, delta_y=height)
        else:
            msg = f"Invalid direction: {direction}"
            logger.error(msg)
            raise ValueError(msg)
        self.wait_for_load()
        self.last_step = Step(self.pw_page, self.config)

    @property
    def last_screenshot(self) -> Image.Image:
        """Get the last screenshot (of the last step)."""
        return self.last_step.artifacts.screenshot
