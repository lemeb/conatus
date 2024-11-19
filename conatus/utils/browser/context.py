"""Browser context module.

A browser context is a container for a set of pages. A [`FullBrowser`](
full.md#conatus.utils.browser.full.FullBrowser) can have one or multiple
contexts. Think of a context as a container for cookies, etc. that are shared
across multiple pages. A browser can have an incognito context in addition to a
normal context, for example.

This module is used in conjunction with the [`Page`](
page.md#conatus.utils.browser.page.Page) module. Each context can have one or
multiple pages.

You can configure some parameters for the context:

* **Screen size**: Settings related to the screen size.

    * `initial_viewport`: The initial size of the viewport. (The viewport size
        can change during the browsing session, I believe.) Default is
        `(1100, 700)`.
    * `device_scale_factor`: The device scale factor. Default is `1.0`.

* **Device settings**: Settings related to the device.

    * `device_type`: The device type. Default is `Desktop Chrome HiDPI`.
"""

import logging
import time
from typing import Any

from playwright.sync_api._generated import Browser as PlaywrightBrowser
from playwright.sync_api._generated import (
    BrowserContext as PWBrowserContext,
)
from playwright.sync_api._generated import (
    Playwright,
)
from pydantic import BaseModel, ConfigDict

from conatus.utils.browser.config import BrowserConfig
from conatus.utils.browser.page import Page

logger = logging.getLogger("conatus")


DEFAULT_VIEWPORT = (1100, 700)
DEFAULT_SCALE_F = 1.0

DEFAULT_DEVICE_TYPE = "Desktop Chrome HiDPI"


class BrowserContext(BaseModel):
    """Browser context module.

    Attributes:
        bc: The Playwright browser context.
        pages: The pages in the context.
        config: The browser configuration.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)
    bc: PWBrowserContext
    pages: list[Page]
    config: BrowserConfig

    # TODO(lemeb): add ways to personalize this
    # CTUS-13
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

    @staticmethod
    def _set_device(
        pw: Playwright,
        initial_viewport: tuple[int, int],
        device_scale_factor: float,
        device_type: str,
    ) -> dict[str, Any]:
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
            Dict[str, Any]: The device configuration.

        Raises:
            TypeError: If `playwright.devices` somehow dysfunctions
                and doesn't return a dict.
        """
        device = pw.devices[device_type]
        if not isinstance(device, dict):  # pragma: no cover
            # This is Playwright behavior that might be hard to test.
            msg = "playwright.devices is not a dict, indicating a problem."
            raise TypeError(msg)
        device["viewport"] = {
            "width": initial_viewport[0],
            "height": initial_viewport[1],
        }
        device["device_scale_factor"] = device_scale_factor
        return device

    def __init__(
        self,
        pw: Playwright,
        instance: PlaywrightBrowser,
        config: BrowserConfig,
    ) -> None:
        """Initialize the browser context."""
        initial_viewport = config.context.initial_viewport
        device_scale_f = config.context.device_scale_factor
        device_type = config.context.device_type
        device = self._set_device(
            pw, initial_viewport, device_scale_f, device_type
        )
        bc = instance.new_context(**device)
        bc = self._init_circumvention_measures(bc)
        page = Page(bc, config)
        data: dict[str, Any] = {}
        data["bc"] = bc
        data["pages"] = [page]
        data["config"] = config
        super().__init__(**data)

    def new_page(self) -> None:
        """Create a new page."""
        page = Page(self.bc, self.config)
        self.pages.append(page)

    def close(self) -> None:
        """Close the browser context.

        Note: Please try to ensure that, if you use this method, you
        also remove the page from the context's list of pages.

        ```python
        from conatus.utils.browser.full import FullBrowser

        browser = FullBrowser()
        bad_context = browser.contexts[0]
        bad_context.close()
        browser.contexts.pop(0)
        ```
        """
        self.bc.close()
