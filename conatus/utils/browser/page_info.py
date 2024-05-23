"""Module for PageInfo class."""

from PIL import Image
from pydantic import BaseModel, ConfigDict

from conatus.utils.browser2.dom_types.nodes import DOMNode


class PageInfo(BaseModel):
    """Page information.

    Used to keep track of the information of a webpage, in
    conjunction to `playwright.sync_api.page.Page`. `PageInfo` is
    just easier to work with.

    Attributes:
        screenshot: Screenshot of the webpage (using `PIL.Image`).
        screenshot_b64: Base64 encoded screenshot of the webpage.
        marked_screenshot: Screenshot of the webpage with marked
            elements.
        marked_screenshot_b64: Base64 encoded screenshot of the webpage
            with marked elements.
        input_elements: Input elements in the webpage.
        clickable_elements: Clickable elements in the webpage.
        nodes: Nodes in the webpage.
        title: Title of the webpage.
        url: URL of the webpage.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)
    screenshot: Image.Image
    screenshot_b64: str
    marked_screenshot: Image.Image | None = None
    marked_screenshot_b64: str | None = None
    input_elements: dict[int, DOMNode]
    clickable_elements: dict[int, DOMNode]
    nodes: list[DOMNode]
    title: str
    url: str
