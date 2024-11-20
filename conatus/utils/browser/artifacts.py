"""Step artifacts for the browser.

To simplify: this module is here to save artifacts (HTML, screenshots, etc.)
that could be potentially be saved during the browsing process.

In detail: this class is used in conjunction to the [`Step`](
step.md#conatus.utils.browser.step.Step) class. Each time a step is executed,
the artifacts are saved in the `StepArtifacts` object.

As a reminder:
![Browser hierarchy](../../NarrativeSlides/NarrativeSlides.032.jpeg)

XXXXX SAVING STUFF

XXXXX WHAT ABOUT THE DOM?
"""

import io
import logging
from typing import ClassVar

from PIL import Image
from playwright.sync_api._generated import (
    Download,
)
from pydantic import BaseModel, ConfigDict

from conatus.io.file import OutputType
from conatus.utils.browser.config import BrowserConfig

logger = logging.getLogger("conatus")


class StepArtifacts(BaseModel):
    """Artifacts related to a page.

    Attributes:
        step_n: The step number.
        dom: The DOM of the page.
        screenshot: Screenshot of the page (Pillow).
        screenshot_b64: Base64 encoded screenshot of the page.
        last_html: The last HTML of the page.
        new_download: A new download, if any.
        config: The browser configuration.
    """

    model_config: ClassVar[ConfigDict] = ConfigDict(
        arbitrary_types_allowed=True
    )
    step_n: int
    screenshot: Image.Image
    screenshot_b64: str
    last_html: str
    new_download: Download | None
    config: BrowserConfig

    def save(self) -> None:
        """Save the artifacts."""
        if self.config.step.save_html:
            self.config.writer.write(
                self.last_html, f"page_{self.step_n}.html", OutputType.LOG
            )
        if self.config.step.save_screenshot:
            buffer = io.BytesIO()
            self.screenshot.save(buffer, format="PNG")
            _ = buffer.seek(0)
            self.config.writer.write(
                buffer, f"screenshot_{self.step_n}.png", OutputType.LOG
            )
        if self.config.step.save_screenshot_b64:
            self.config.writer.write(
                self.screenshot_b64,
                f"screenshot_{self.step_n}_b64.txt",
                OutputType.LOG,
            )
