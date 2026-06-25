"""Step module for a page.

This module is used in conjunction with the [`Page`](
page.md#conatus_browser.browser.page.Page) module. Each time a page does
some navigation, a new step is created. Think of it like visiting a new URL, or
clicking a button, etc.
"""
# pyright: reportUninitializedInstanceVariable=false

import logging

from conatus_common.run_async import run_async
from PIL import Image
from playwright.async_api import Page as PWPage

from conatus_browser.browser.artifacts import StepArtifacts
from conatus_browser.browser.config import BrowserConfig
from conatus_browser.browser.dom.nodes import DOMNode
from conatus_browser.browser.dom.processed import ProcessedDOM
from conatus_browser.browser.post_processing.draw import (
    NodeInputClick,
    draw_boxes_async,
    get_input_click_nodes,
)
from conatus_browser.browser.post_processing.screenshot import (
    get_screenshots_async,
)

logger = logging.getLogger("conatus")


class Step:
    """Step module for a page.

    Attributes:
        step_n: The step number.
        input_elements: Input elements in the web page.
        clickable_elements: Clickable elements in the web page.
        nodes: Nodes in the web page.
        title: Title of the web page.
        url: URL of the web page.
        artifacts: Step-related artifacts.
        config: The browser configuration.
        pw_page: The Playwright page.
        last_step_n: The number of the last step.
        input_click_nodes: Input and clickable nodes in the web page.
    """

    step_n: int
    input_elements: dict[int, DOMNode]
    clickable_elements: dict[int, DOMNode]
    nodes: list[DOMNode]
    page_title: str
    page_url: str
    artifacts: StepArtifacts
    pw_page: PWPage
    config: BrowserConfig
    last_step_n: int
    input_click_nodes: dict[int, NodeInputClick]

    async def _finish_init(self) -> None:
        """Finishes the initialization of the step."""
        step_n = self.last_step_n + 1
        # Calling this method means we will create a new CDPSession
        # on top of the current page. We do this to make it easier to
        # create `Step` objects, but this might come at a performance cost.
        processed_dom = await ProcessedDOM.from_page_async(self.pw_page)
        last_html = await self.pw_page.content()
        self.input_elements = processed_dom.input_elements
        self.clickable_elements = processed_dom.clickable_elements
        if self.config.step.draw_boxes:
            await draw_boxes_async(step=self)
        else:
            self.input_click_nodes = get_input_click_nodes(
                self.input_elements, self.clickable_elements
            )
        if self.config.step.take_screenshots:
            s_shot, s_shot_b64 = await get_screenshots_async(self.pw_page)
        else:
            s_shot = Image.new("RGB", (1, 1), (255, 255, 255))
            s_shot_b64 = ""
        self.nodes = processed_dom.nodes
        self.page_title = processed_dom.page_title
        self.page_url = processed_dom.page_url
        self.config = self.config
        artifacts = StepArtifacts(
            screenshot=s_shot,
            screenshot_b64=s_shot_b64,
            last_html=last_html,
            new_download=None,
            config=self.config,
            step_n=step_n,
        )
        self.artifacts = artifacts
        artifacts.save()
        self.step_n = step_n

    @classmethod
    async def init_async(
        cls,
        pw_page: PWPage,
        config: BrowserConfig,
        last_step_n: int = -1,
    ) -> "Step":
        """Create a step in async mode.

        Args:
            pw_page: The Playwright page.
            config: The browser configuration.
            last_step_n: The number of the last step.

        Returns:
            The `Step` object.
        """
        step = cls(pw_page, config, last_step_n, async_init=True)
        await step._finish_init()
        return step

    def __init__(
        self,
        pw_page: PWPage,
        config: BrowserConfig,
        last_step_n: int = -1,
        *,
        async_init: bool = False,
    ) -> None:
        """Initialize the step.

        Args:
            pw_page: The Playwright page.
            config: The browser configuration.
            last_step_n: The number of the last step.
            async_init: Whether this function is called in an async context.
                Users should not set this parameter. Defaults to False.
        """
        self.pw_page = pw_page
        self.config = config
        self.last_step_n = last_step_n
        if not async_init:
            run_async(self._finish_init(), loop=pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
