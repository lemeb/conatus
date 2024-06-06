"""Step module for a page.

This module is used in conjunction with the [`Page`](
page.md#conatus.utils.browser.page.Page) module. Each time a page does
some navigation, a new step is created. Think of it like visiting a new URL, or
clicking a button, etc.
"""

import logging
from typing import Any

from playwright.sync_api._generated import (
    Page as PWPage,
)
from pydantic import BaseModel

from conatus.utils.browser.artifacts import StepArtifacts
from conatus.utils.browser.config import BrowserConfig
from conatus.utils.browser.dom_types.chrome import ChromeDOM
from conatus.utils.browser.dom_types.nodes import DOMNode
from conatus.utils.browser.processing.dom import (
    create_all_dom_nodes,
)
from conatus.utils.browser.processing.screenshot import get_screenshots

logger = logging.getLogger("conatus")


class Step(BaseModel):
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
    """

    step_n: int
    input_elements: dict[int, DOMNode]
    clickable_elements: dict[int, DOMNode]
    nodes: list[DOMNode]
    title: str
    url: str
    artifacts: StepArtifacts
    config: BrowserConfig

    def __init__(
        self,
        pw_page: PWPage,
        config: BrowserConfig,
        last_step_n: int = -1,
        **data: Any,  # noqa: ANN401
    ) -> None:
        """Initialize the step."""
        step_n = last_step_n + 1
        s_shot, s_shot_b64 = get_screenshots(pw_page)
        # Calling this method means we will create a new CDPSession
        # on top of the current page. We do this to make it easier to
        # create `Step` objects, but this might come at a performance cost.
        chrome_dom = ChromeDOM.from_page(pw_page)
        width = pw_page.evaluate("window.screen.width")
        title = chrome_dom.page_title
        url = chrome_dom.page_url
        _ = chrome_dom.get_device_pixel_ratio(width)
        nodes, input_elements, clickable_elements, _ = create_all_dom_nodes(
            chrome_dom, width
        )
        last_html = pw_page.content()
        artifacts = StepArtifacts(
            screenshot=s_shot,
            screenshot_b64=s_shot_b64,
            last_html=last_html,
            new_download=None,
            config=config,
            step_n=step_n,
        )
        artifacts.save()
        data["input_elements"] = input_elements
        data["clickable_elements"] = clickable_elements
        data["nodes"] = nodes
        data["title"] = title
        data["url"] = url
        data["config"] = config
        data["artifacts"] = artifacts
        data["step_n"] = step_n
        super().__init__(**data)
