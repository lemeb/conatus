"""Browser context module.

A browser context is a container for a set of pages. A [`FullBrowser`](
full.md#conatus_browser.browser.full.FullBrowser) can have one or multiple
contexts. Think of a context as a container for cookies, etc. that are shared
across multiple pages. A browser can have an incognito context in addition to a
normal context, for example.

This module is used in conjunction with the [`Page`](
page.md#conatus_browser.browser.page.Page) module. Each context can have one or
multiple pages.

# Configuration

You can configure some parameters for the context:

* **Screen size**: Settings related to the screen size.

  * `initial_viewport`: The initial size of the viewport. (The viewport size
        can change during the browsing session, I believe.) Default is
        (1100, 700).
  * `device_scale_factor`: The device scale factor. Default is 1.0.

* **Device settings**: Settings related to the device.

  * `device_type`: The device type. Default is `Desktop Chrome HiDPI`.

!!! note
    You have to pass a full [`BrowserConfig`](
    config.md#conatus_browser.browser.config.BrowserConfig) instance during
    instantiation of the context, not just the context configuration.
"""
# pyright: reportUninitializedInstanceVariable=false

import logging
import time
from typing import ClassVar

from conatus_common.run_async import run_async
from playwright.async_api import Browser as PlaywrightBrowser
from playwright.async_api import BrowserContext as PWBrowserContext
from playwright.async_api import Page as PWPage
from playwright.async_api import Playwright
from pydantic import BaseModel, ConfigDict, Field

from conatus_browser.browser.config import (
    DEFAULT_SCALE_F,
    DEFAULT_VIEWPORT,
    BrowserConfig,
)
from conatus_browser.browser.page import Page

logger = logging.getLogger("conatus")


DEFAULT_DEVICE_TYPE = "Desktop Chrome HiDPI"


class Viewport(BaseModel):
    """Viewport size.

    Similar to `playwright._impl._api_structures.ViewportSize`.
    """

    width: int = Field(gt=200)
    """The width, in pixels. Need to be greater than 200."""

    height: int = Field(gt=200)
    """The height, in pixels. Need to be greater than 200."""


DEFAULT_VIEWPORT_OBJ = Viewport(
    width=DEFAULT_VIEWPORT[0], height=DEFAULT_VIEWPORT[1]
)

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"
    " (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


class DeviceConfig(BaseModel):
    """Device configuration.

    Acts as a wrapper around what Playwright calls a device.

    More information can be found in the Playwright documentation:
    [https://playwright.dev/python/docs/api/class-playwright#playwright-devices](
    https://playwright.dev/python/docs/api/class-playwright#playwright-devices)
    """

    user_agent: str
    """The user agent."""

    viewport: Viewport
    """The viewport size. Defaults to (1100, 700)."""

    device_scale_factor: float
    """The device scale factor. Defaults to 1.0."""

    is_mobile: bool
    """Whether the device is mobile."""

    has_touch: bool
    """Whether the device has touch."""

    default_browser_type: str
    """The default browser type."""

    def __init__(self, **data: str | Viewport | float | bool) -> None:
        """Initialize the device configuration."""
        if "viewport" not in data:
            data["viewport"] = DEFAULT_VIEWPORT_OBJ
        if "device_scale_factor" not in data:
            data["device_scale_factor"] = DEFAULT_SCALE_F
        if "is_mobile" not in data:
            data["is_mobile"] = False
        if "has_touch" not in data:
            data["has_touch"] = False
        if "default_browser_type" not in data:
            data["default_browser_type"] = "chrome"
        if "user_agent" not in data:
            data["user_agent"] = DEFAULT_USER_AGENT
        super().__init__(**data)


class BrowserContext:
    """Browser context module."""

    model_config: ClassVar[ConfigDict] = ConfigDict(
        arbitrary_types_allowed=True
    )
    bc: PWBrowserContext
    """The Playwright browser context."""

    pages: list[Page]
    """The pages in the context."""

    config: BrowserConfig
    """The browser configuration."""

    device: DeviceConfig
    """The device configuration."""

    # TODO(lemeb): add ways to personalize this
    # CTUS-13
    async def _init_circumvention_measures(
        self, bc: PWBrowserContext | None = None
    ) -> PWBrowserContext:
        """Implements a variety of anti-circumvention measures.

        !!! warning

            This method is async.

        Args:
            bc (PWBrowserContext, optional): The Playwright browser context.
                Defaults to None, in which case the context is taken from the
                class attribute.

        Returns:
            PWBrowserContext: The Playwright browser context.
        """
        if not bc:
            bc = self.bc
        await bc.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', "
            "{get: () => undefined})"
        )
        await bc.add_cookies(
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

    @staticmethod
    def _set_device(
        pw: Playwright,
        *,
        initial_viewport: tuple[int, int],
        device_scale_factor: float,
        device_type: str,
    ) -> DeviceConfig:
        """Sets the device configuration for the browser context.

        For now, we only use the `Desktop Chrome HiDPI` device type. It's
        hardcoded.

        Args:
            pw: The Playwright instance. Should be passed in from the
                `FullBrowser` class.
            initial_viewport: The initial viewport size.
            device_scale_factor: The device scale factor.
            device_type: The device type. Defaults to `Desktop Chrome HiDPI`.

        Returns:
            DeviceConfig: The device configuration.
        """
        devices: dict[str, DeviceConfig] = {
            str(name): DeviceConfig(**data)  # pyright: ignore[reportUnknownArgumentType]
            for name, data in pw.devices.items()  # pyright: ignore[reportUnknownVariableType, reportUnknownMemberType]
        }
        device = devices[device_type]
        device.viewport = Viewport(
            width=initial_viewport[0], height=initial_viewport[1]
        )
        device.device_scale_factor = device_scale_factor
        return device

    @classmethod
    async def init_async(
        cls,
        pw: Playwright,
        browser_instance: PlaywrightBrowser,
        config: BrowserConfig,
    ) -> "BrowserContext":
        """Create a BrowserContext instance in an async context.

        Args:
            pw: The Playwright instance.
            browser_instance: The Playwright browser instance.
            config: The browser configuration.

        Returns:
            BrowserContext: The browser context.
        """
        instance = cls(
            pw=pw,
            browser_instance=browser_instance,
            config=config,
            async_init=True,
        )
        await instance._finish_init(browser_instance, config)
        return instance

    async def _finish_init(
        self,
        instance: PlaywrightBrowser,
        config: BrowserConfig,
    ) -> None:
        """Finishes the initialization of the browser context."""
        bc = await instance.new_context(**self.device.model_dump())  # pyright: ignore[reportAny]
        self.bc = await self._init_circumvention_measures(bc)
        self.pages = [await Page.init_async(self.bc, config)]

        async def create_new_page_async(pw_page: PWPage) -> None:
            """Create a new page in an async context."""
            page = await Page.init_async(self.bc, self.config, pw_page)
            logger.warning(f"Created new page: {page}")
            self.pages.append(page)

        self.bc.on("page", create_new_page_async)

    def __init__(
        self,
        pw: Playwright,
        browser_instance: PlaywrightBrowser,
        config: BrowserConfig,
        *,
        async_init: bool = False,
    ) -> None:
        """Initialize the browser context.

        # Init in sync or async context

        You can initialize the browser context in a sync or async context:

        ```python
        from conatus_browser.browser.context import BrowserContext
        from conatus_browser.browser.full import FullBrowser

        browser = FullBrowser(headless=True)
        pw, browser_instance, cfg = browser.pw, browser.instance, browser.config

        # Sync context
        context = BrowserContext(pw, browser_instance, cfg)

        # Async context
        # context = await BrowserContext.init_async(pw, browser_instance, cfg)
        ```

        Args:
            pw: The Playwright instance.
            browser_instance: The Playwright browser instance.
            config: The browser configuration.
            async_init: Whether this function is called in an async context.
                Users should not set this parameter. Defaults to False.
        """
        initial_viewport = config.context.initial_viewport
        device_scale_f = config.context.device_scale_factor
        device_type = config.context.device_type
        self.device = self._set_device(
            pw,
            initial_viewport=initial_viewport,
            device_scale_factor=device_scale_f,
            device_type=device_type,
        )
        self.config = config
        if async_init is False:
            run_async(
                self._finish_init(browser_instance, config),
                loop=pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
            )

    async def new_page_async(self) -> None:
        """Create a new page in an async context."""
        page = await Page.init_async(self.bc, self.config)
        self.pages.append(page)

    def new_page(self) -> None:
        """Create a new page."""
        run_async(self.new_page_async(), loop=self.bc._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]

    async def close_async(self) -> None:
        """Close the browser context in an async context."""
        await self.bc.close()

    def close(self) -> None:
        """Close the browser context.

        !!! warning
            Please try to ensure that, if you use this method, you also
            remove the page from the context's list of pages.

        ```python
        from conatus_browser.browser.full import FullBrowser

        browser = FullBrowser()
        bad_context = browser.contexts[0]
        bad_context.close()
        browser.contexts.pop(0)
        ```
        """
        run_async(self.close_async(), loop=self.bc._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
