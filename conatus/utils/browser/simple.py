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

import sys

from PIL import Image

from conatus.io.file import FileWriter
from conatus.utils.browser.config import BrowserConfig, BrowserConfigDict
from conatus.utils.browser.full import FullBrowser
from conatus.utils.browser.page import Page
from conatus.utils.browser.step import Step
from conatus.utils.run_async import run_async

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]


class SimpleBrowser:
    """Simple browser class."""

    b: FullBrowser

    def __init__(
        self,
        *,
        config: BrowserConfigDict | None = None,
        # I promise we'll be a good steward of this mutable dict.
        headless: bool = True,
        writer: FileWriter | None = None,
    ) -> None:
        """Initialize the simple browser.

        Args:
            config: The configuration for the browser, browser contexts, and
                pages. See the [`FullBrowser`](
                full.md#conatus.utils.browser.full.FullBrowser) class for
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

    def llm_image_repr(self) -> tuple[str, str]:
        """The representation of the current page for the LLM.

        Returns:
            (str): The text caption.
            (str): The image data, encoded in base64.
        """
        return (
            (f"url={self.page_url}, " + f"title='{self.page_title}'"),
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
        if viewport_size is None:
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
        if viewport_size is None:
            return None
        return viewport_size["height"]

    # TODO(lemeb): Add more properties to retrieve current step and step
    # artifacts. And then modify the docstrings that aren't up-to-date (like
    # browser.post_processing.draw)
    # CTUS-31
