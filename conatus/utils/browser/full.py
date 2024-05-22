"""Browser instance module.

The original implementation of the browser was inspired by [Globot](
https://github.com/Globe-Engineer/globot) and [WebVoyager](
https://github.com/minorjerry/webvoyager). Thanks to them.

## Mapping the Playwright hierarchy to the Conatus browser classes

A `Browser` module is essentially a wrapper around Playwright. To
understand how `Browser` works, it is essential to do a little primer on
the architecture of Playwright, and especially the hierarchy of its
abstractions:

* A **Playwright instance** controls one or multiple browser instances.
  Playwright can launch a Chrome browser, a Webkit browser, and a second
  Chromium browser, if it so wishes. _Important: we don't do that here. We only
  use one browser at a time._

  * The equivalent of the Playwright instance in Conatus is the [`Browser`](
    browser.md#conatus.utils.browser.browser.Browser) class.

* A **Playwright browser instance** controls one or multiple browser contexts.
  Think of it as having one normal Chrome window, and one incognito Chrome
  window.

  * The Conatus equivalent of a Playwright browser instance is still the
  [`Browser`](browser.md#conatus.utils.browser.browser.Browser) class.

* A **Playwright browser context** controls one or multiple pages. Think of a
  page as one tab in the browser.

  * The Conatus equivalent of a Playwright browser context is
  [`BrowserContext`](
  browser_context.md#conatus.utils.browser.context.BrowserContext)
  class, which encapsulates the Playwright `BrowserContext`, and adds some extra
  functionality.

* And so a **Playwright page** is the lowest level of abstraction in Playwright.

  * We keep track of each page in the [`Page`](
  page.md#conatus.utils.browser.page.Page) class, which encapsulates the
  Playwright `Page`, and adds some extra functionality.

* We implement one additional class: [`Step`](
  step.md#conatus.utils.browser.step.Step). We think of every time a page
  changes as a step. This class keeps track of static information at every load,
  such as screenshots, the HTML data, etc.

  * A related class is [`StepArtifacts`](
    step.md#conatus.utils.browser.step.StepArtifacts), which keeps track of
    the various saveable artifacts related to a page.

This might sound like a lot. In fact, most of the time, you will only want to
use the [`SimpleBrowser`](
simple_browser.md#conatus.utils.browser.simple.SimpleBrowser) class, which
provides a simpler interface to the browser (albeit with a few constraints).
"""

import logging
import time
from typing import Any

from PIL import Image
from playwright.sync_api import sync_playwright
from playwright.sync_api._generated import Browser as PlaywrightBrowser
from playwright.sync_api._generated import (
    BrowserContext as PWBrowserContext,
)
from playwright.sync_api._generated import (
    CDPSession,
    Download,
    Playwright,
)
from playwright.sync_api._generated import (
    Page as PWPage,
)
from pydantic import BaseModel, ConfigDict

from conatus.utils.browser import crawling
from conatus.utils.browser.nodes import DOMNode

logger = logging.getLogger("conatus")


class StepArtifacts(BaseModel):
    """Artifacts related to a page.

    Attributes:
        dom: The DOM of the page.
        screenshot: Screenshot of the page (Pillow).
        screenshot_b64: Base64 encoded screenshot of the page.
        last_html: The last HTML of the page.
        new_download: A new download, if any.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)
    screenshot: Image.Image
    screenshot_b64: str
    last_html: str
    new_download: Download | None


class Step(BaseModel):
    """Step module for a page.

    Attributes:
        step_n: The step number.
        input_elements: Input elements in the web page.
        clickable_elements: Clickable elements in the web page.
        nodes: Nodes in the web page.
        title: Title of the web page.
        url: URL of the web page.
        artifacts: Step-related artifacts.
    """

    step_n: int = 0
    input_elements: dict[int, DOMNode]
    clickable_elements: dict[int, DOMNode]
    nodes: list[DOMNode]
    title: str
    url: str
    artifacts: StepArtifacts

    def __init__(
        self,
        pw_page: PWPage,
        cdp_session: CDPSession,
        last_step_n: int = -1,
        **data: Any,  # noqa: ANN401
    ) -> None:
        """Initialize the step."""
        data["step_n"] = last_step_n + 1
        s_shot = crawling.screenshot_page(pw_page)
        s_shot_b64 = crawling.get_base64_screenshot(s_shot, 1024)
        dom = crawling.get_chrome_dom(cdp_session)
        title = crawling.get_page_title(dom)
        url = crawling.get_page_url(dom)
        width = pw_page.evaluate("window.screen.width")
        nodes, input_elements, clickable_elements, elements_count = (
            crawling.create_all_dom_nodes(dom, width)
        )
        last_html = pw_page.content()
        data["input_elements"] = input_elements
        data["clickable_elements"] = clickable_elements
        data["nodes"] = nodes
        data["title"] = title
        data["url"] = url
        data["artifacts"] = StepArtifacts(
            screenshot=s_shot,
            screenshot_b64=s_shot_b64,
            last_html=last_html,
            new_download=None,
        )
        super().__init__(**data)


DEFAULT_HARD_TIMEOUT = 20000
DEFAULT_SOFT_TIMEOUT = 10000
DEFAULT_TIME_DELTA = 0.5
DEFAULT_STABILITY_THRESHOLD = 0.99


# TODO (lemeb): Maybe worth it to move `artifacts` to `BrowserContext`?
# CTUS-10
class Page(BaseModel):
    """Page module.

    Attributes:
        pw_page: The Playwright page instance.
        last_step: The current step.
        cdp_session: The CDP session.
        hard_timeout: The hard timeout for the page, as encoded in Playwright.
        soft_timeout: The soft timeout for the page, which is a looser
            constraint that we manage.
        stability_threshold: The threshold for page stability.
        time_delta: The time delta at which we check for page stability.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)
    pw_page: PWPage
    last_step: Step
    cdp_session: CDPSession
    hard_timeout: int = DEFAULT_HARD_TIMEOUT
    soft_timeout: int = DEFAULT_SOFT_TIMEOUT
    stability_threshold: float = DEFAULT_STABILITY_THRESHOLD
    time_delta: float = DEFAULT_TIME_DELTA

    def __init__(
        self,
        bc: PWBrowserContext,
        **data: Any,  # noqa: ANN401
    ) -> None:
        """Initialize the page."""
        pw_page = bc.new_page()
        cdp_session = pw_page.context.new_cdp_session(pw_page)
        data["pw_page"] = pw_page
        data["cdp_session"] = cdp_session
        data["last_step"] = Step(pw_page, cdp_session)
        data["hard_timeout"] = data.get("hard_timeout", DEFAULT_HARD_TIMEOUT)
        data["soft_timeout"] = data.get("soft_timeout", DEFAULT_SOFT_TIMEOUT)
        data["stability_threshold"] = data.get(
            "stability_threshold", DEFAULT_STABILITY_THRESHOLD
        )
        data["time_delta"] = data.get("time_delta", DEFAULT_TIME_DELTA)
        super().__init__(**data)

    def close(self) -> None:
        """Close the page.

        Note: Please try to ensure that, if you use this method, you
        also remove the page from the context's list of pages.

        ```python
        bad_page = context.pages[0]
        bad_page.close()
        context.pages.pop(0)
        ```
        """
        self.pw_page.close()

    def wait_for_load(
        self,
    ) -> None:
        """Waits for the page to load.

        Raises:
            ValueError: If the CDP client is not initialized.
        """
        dom: dict[str, Any] = {}
        dt = self.time_delta
        stable_time: float = 0.0
        logger.info("Waiting for page to load...")
        logger.debug(
            f"Hard timeout: {self.hard_timeout}s; "
            f"Soft timeout: {self.soft_timeout}s; "
            f"Time delta: {dt*1000}ms; "
            f"iterations: {self.soft_timeout // dt}"
        )
        start_time = time.time()
        for _ in range(int(self.soft_timeout / dt)):
            if time.time() - start_time > self.soft_timeout:
                logger.debug("Timeout reached.")
                break
            new_dom = self.cdp_session.send(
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

            if stable_time >= self.stability_threshold:
                break

            time.sleep(dt)
            dom = new_dom
        logger.info("Loading complete.")

    def goto(self, url: str) -> None:
        """Go to a URL."""
        self.pw_page.goto(url, timeout=self.hard_timeout)
        self.cdp_session = self.pw_page.context.new_cdp_session(self.pw_page)
        self.wait_for_load()
        self.last_step = Step(self.pw_page, self.cdp_session)


DEFAULT_VIEWPORT = (1100, 700)
DEFAULT_SCALE_F = 1.0


class BrowserContext(BaseModel):
    """Browser context module.

    Attributes:
        bc: The Playwright browser context.
        pages: The pages in the context.
        viewport: The size of the viewport.
        device_scale_factor: The device scale factor.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)
    bc: PWBrowserContext
    pages: list[Page]
    viewport: tuple[int, int] = DEFAULT_VIEWPORT
    device_scale_factor: int | float = DEFAULT_SCALE_F

    def _init_circumvention_measures(
        self, bc: PWBrowserContext | None = None
    ) -> PWBrowserContext:
        """Implements a variety of anti-circumvention measures.

        Args:
            bc (PWBrowserContext, optional): The Playwright browser context.
                Defaults to None, in which case the context is taken from the
                class attribute.

        Returns:
            None

        Raises:
            ValueError: If the context is not initialized. This should
                never happen, though.
        """
        if not bc:
            bc = self.bc
        bc.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', "
            "{get: () => undefined})"
        )
        bc.add_cookies(
            [
                {
                    "name": "cookie_name",
                    "value": "cookie_value",
                    "domain": "example.com",
                    "path": "/",
                    "expires": int(time.time()) + 3600,
                }
            ]
        )
        return bc

    def _set_device(
        self,
        pw: Playwright,
        viewport: tuple[int, int],
        device_scale_factor: float,
    ) -> dict[str, Any]:
        """Sets the device configuration for the browser context.

        For now, we only use the `Desktop Chrome HiDPI` device. It's hardcoded.

        Args:
            pw: The Playwright instance. Should be passed in from the
                `Browser` class.
            viewport: The viewport size.
            device_scale_factor: The device scale factor.

        Returns:
            Dict[str, Any]: The device configuration.

        Raises:
            TypeError: If `playwright.devices` somehow dysfunctions
                and doesn't return a dict.
        """
        device = pw.devices["Desktop Chrome HiDPI"]
        if not isinstance(device, dict):
            msg = "playwright.devices is not a dict, indicating a problem."
            raise TypeError(msg)
        device["viewport"] = {
            "width": viewport[0],
            "height": viewport[1],
        }
        device["device_scale_factor"] = device_scale_factor
        return device

    def __init__(
        self,
        pw: Playwright,
        instance: PlaywrightBrowser,
        options: dict[str, dict[str, Any]] = {},  # noqa: B006
        # I promise we'll be a good steward of this mutable dict.
        **data: Any,  # noqa: ANN401
    ) -> None:
        """Initialize the browser context."""
        viewport = data.get("viewport", DEFAULT_VIEWPORT)
        device_scale_f = data.get("device_scale_factor", DEFAULT_SCALE_F)
        device = self._set_device(pw, viewport, device_scale_f)
        bc = instance.new_context(**device)
        bc = self._init_circumvention_measures(bc)
        page_opts = options.get("page", {})
        page = Page(bc, **page_opts)
        data["bc"] = bc
        data["pages"] = [page]
        super().__init__(**data)

    def new_page(self) -> None:
        """Create a new page."""
        page = Page(self.bc)
        self.pages.append(page)

    def close(self) -> None:
        """Close the browser context.

        Note: Please try to ensure that, if you use this method, you
        also remove the page from the context's list of pages.

        ```python
        bad_context = browser.contexts[0]
        bad_context.close()
        browser.contexts.pop(0)
        ```
        """
        self.bc.close()


class Browser(BaseModel):
    """Browser instance module.

    Attributes:
        headless: Whether to run the browser in headless mode.
        pw: The Playwright instance.
        instance: The Playwright browser instance.
        config: The configuration of the browser.
        contexts: The browser context.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)
    headless: bool = True
    pw: Playwright
    instance: PlaywrightBrowser
    contexts: list[BrowserContext]

    def __init__(
        self,
        options: dict[str, dict[str, Any]] = {},  # noqa: B006
        # I promise we'll be a good steward of this mutable dict.
        **data: Any,  # noqa: ANN401
    ) -> None:
        """Initialize the browser."""
        pw = sync_playwright().start()
        headless = data.get("headless", True)
        instance = pw.chromium.launch(headless=headless)
        context_opts = options.get("context", {})
        context = BrowserContext(pw, instance, options, **context_opts)
        data["pw"] = pw
        data["instance"] = instance
        data["contexts"] = [context]
        super().__init__(**data)

    def close(self) -> None:
        """Close the browser."""
        self.instance.close()

    @property
    def current_page(self) -> Page:
        """Get the current page.

        We define current page as the last page in the last context.

        Returns:
            Page: The current page.
        """
        return self.contexts[-1].pages[-1]


if __name__ == "__main__":
    browser = Browser(
        headless=False,
        options={
            "context": {"viewport": (1200, 800)},
            "page": {"hard_timeout": 10000},
        },
    )
    browser.current_page.goto("https://google.com")
