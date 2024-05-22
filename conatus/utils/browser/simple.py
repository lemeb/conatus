"""Simple browser class.

This class encapsulates the [`Browser`](
browser.md#conatus.utils.browser.browser.Browser) class, but provides a simpler
interface for developers. In particular, this browser makes a few assumptions:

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

# TODO (lemeb): Support popups from a root page in `SimpleBrowser`.
# CTUS-9

from pydantic import BaseModel

from conatus.utils.browser.full import Browser


class SimpleBrowser(BaseModel):
    """Simple browser class."""

    b: Browser

    def __init__(self, *, headless: bool = True) -> None:
        """Initialize the simple browser."""
        b = Browser(headless=headless)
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


if __name__ == "__main__":
    sb = SimpleBrowser(headless=False)
    sb.goto("https://example.com")
    sb.close()
