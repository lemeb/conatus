"""Step artifacts for the browser.

To simplify: this module is here to save artifacts (HTML, screenshots, etc.)
that could be potentially be saved during the browsing process.

In detail: this class is used in conjunction to the [`Step`](
step.md#conatus.utils.browser.step.Step) class. Each time a step is executed,
the artifacts are saved in the `StepArtifacts` object.

XXXXX SAVING STUFF
XXXXX WHAT ABOUT THE DOM?
"""

import logging

from PIL import Image
from playwright.sync_api._generated import (
    Download,
)
from pydantic import BaseModel, ConfigDict

from conatus.utils.browser2.config import BrowserConfig

logger = logging.getLogger("conatus")


class StepArtifacts(BaseModel):
    """Artifacts related to a page.

    Attributes:
        dom: The DOM of the page.
        screenshot: Screenshot of the page (Pillow).
        screenshot_b64: Base64 encoded screenshot of the page.
        last_html: The last HTML of the page.
        new_download: A new download, if any.
        config: The browser configuration.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)
    screenshot: Image.Image
    screenshot_b64: str
    last_html: str
    new_download: Download | None
    config: BrowserConfig
