"""Browser utilities.

The original implementation of the browser was inspired by
[Globot](https://github.com/Globe-Engineer/globot) and
[WebVoyager](https://github.com/minorjerry/webvoyager). Thanks
to them.
"""

from playwright.sync_api._generated import Browser as PlaywrightBrowser
from playwright.sync_api._generated import (
    BrowserContext,
    CDPSession,
    Download,
    Playwright,
)
from playwright.sync_api._generated import Page as PWPage
from pydantic import ConfigDict

from conatus.utils.browser.page_info import PageInfo


class Browser:
    """Browser instance class.

    Attributes:
    ----------
    headless: Whether the browser should be headless.
    """

    headless: bool
    model_config = ConfigDict(arbitrary_types_allowed=True)
    active: bool = False
    """Whether the browser is active."""
    viewport: tuple[int, int] = (1100, 700)
    device_scale_factor: int | float = 1.0
    playwright_timeout: int | float = 20
    soft_timeout: int | float = 10
    time_delta: int | float = 0.5
    playwright: Playwright | None = None
    instance: PlaywrightBrowser | None = None
    context: BrowserContext | None = None
    pw_page: PWPage | None = None
    page_info: PageInfo | None = None
    cdp_client: CDPSession | None = None
    last_html: str | None = None
    new_download: Download | None = None
    page_number: int = 0
