"""Simple browser class.

This class encapsulates the [`FullBrowser`](
full.md#conatus.utils.browser.full.FullBrowser) class, but provides a
simpler interface for developers. In particular, this browser makes a few
assumptions:

* There's only one Playwright context in the browser.
* There's only one page open at any given time. We will support popups from a
  root page at a later date.

This class is meant to be used for simple browsing tasks, and exposes basic
functions:

* `start`: Start the browser.
* `stop`: Stop the browser.
* `goto`: Go to a URL.
* `scroll`: Scroll the page.
"""

# TODO(lemeb): Support popups from a root page in `SimpleBrowser`.
# CTUS-9

from typing import Any

from PIL import Image
from pydantic import BaseModel

from conatus.io.file import FileWriter
from conatus.utils.browser.config import BrowserConfig
from conatus.utils.browser.full import FullBrowser
from conatus.utils.browser.page import Page
from conatus.utils.browser.step import Step


class SimpleBrowser(BaseModel):
    """Simple browser class."""

    b: FullBrowser

    def __init__(
        self,
        *,
        config: dict[str, dict[str, Any]] = {},  # noqa: B006 # pyright: ignore[reportCallInDefaultInitializer]
        # I promise we'll be a good steward of this mutable dict.
        headless: bool = True,
        writer: FileWriter | None = None,
    ) -> None:
        """Initialize the simple browser.

        Args:
            config: The configuration for the browser, browser contexts, and\
                pages. See the [`FullBrowser`](
                full.md#conatus.utils.browser.full.FullBrowser) class for
                more information.
            headless: Whether to run the browser in headless mode.
            writer: The file writer that handles writing logs and outputs.
        """
        b = FullBrowser(
            headless=headless,
            config=BrowserConfig(config),
            writer=writer,
        )
        super().__init__(b=b)

    def goto(self, url: str) -> None:
        """Go to a URL.

        Args:
            url: The URL to go to.
        """
        self.b.current_page.goto(url)

    def close(self) -> None:
        """Close the browser."""
        self.b.close()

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

    @property
    def last_screenshot(self) -> Image.Image:
        """The latest screenshot."""
        return self.step.artifacts.screenshot

    # TODO(lemeb): Add more properties to retrieve current step and step
    # artifacts. And then modify the docstrings that aren't up-to-date (like
    # browser.post_processing.draw)
    # CTUS-31
