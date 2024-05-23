"""Browser instance module.

The original implementation of the browser was inspired by
[Globot](https://github.com/Globe-Engineer/globot) and
[WebVoyager](https://github.com/minorjerry/webvoyager). Thanks
to them.
"""

import json
import logging
import os
import time
from pathlib import Path
from typing import Any

from PIL import Image
from playwright.sync_api import sync_playwright
from playwright.sync_api._generated import Browser as PlaywrightBrowser
from playwright.sync_api._generated import (
    BrowserContext,
    CDPSession,
    Download,
    Playwright,
)
from playwright.sync_api._generated import Page as PWPage
from pydantic import BaseModel, ConfigDict

from conatus.utils.browser.page_info import PageInfo
from conatus.utils.browser2.dom_types.chrome import ChromeDOM
from conatus.utils.browser2.dom_types.nodes import DOMNode
from conatus.utils.browser2.processing.dom import (
    create_all_dom_nodes,
    get_chrome_dom,
    get_page_title,
    get_page_url,
)
from conatus.utils.browser2.processing.screenshot import get_screenshots

logger = logging.getLogger("conatus")

NodeInputClick = list[tuple[DOMNode, bool, bool]]


class Browser(BaseModel):
    """Browser instance.

    Attributes:
        headless: Whether the browser should be headless.
        page_info: Page information, as a PageInfo instance.
        active: Whether the browser is active.
        viewport: Viewport size (width, height).
        device_scale_factor: Device scale factor (zoom).
        playwright_timeout: Hard timeout (hard-coded in Playwright) for
            checking on page load.
        soft_timeout: Soft timeout for checking on page load.
        time_delta: Time delta for checking whether a page finished loading.
        last_html: The last HTML content.
        new_download: The newest download.
        page_number: The page number.
        playwright: Playwright instance.
        instance: Playwright browser instance.
        context: Playwright browser context.
        pw_page: Playwright page.
        cdp_client: Playwright CDP client.
    """

    model_config = ConfigDict(arbitrary_types_allowed=True)
    # Status
    active: bool = False

    # Internals
    playwright: Playwright | None = None
    instance: PlaywrightBrowser | None = None

    # Context
    context: BrowserContext | None = None

    # Browser Config
    headless: bool
    viewport: tuple[int, int] = (1100, 700)
    device_scale_factor: int | float = 1.0

    # Page
    pw_page: PWPage | None = None
    page_info: PageInfo | None = None
    playwright_timeout: int | float = 20
    soft_timeout: int | float = 10
    time_delta: int | float = 0.5
    cdp_client: CDPSession | None = None

    # Artifacts
    last_html: str | None = None
    new_download: Download | None = None
    page_number: int = 0

    def _check_active_pw_page(self) -> PWPage:
        """Check if the Playwright page is active.

        Returns:
            PWPage: The Playwright page.

        Raises:
            ValueError: If the Playwright page is not active.
        """
        if not self.pw_page:
            msg = (
                "Page is not initialized. "
                "We won't start the Playwright browser for you."
            )
            logger.error(msg)
            raise ValueError(msg)
        return self.pw_page

    def _check_active_cdp_client(self) -> CDPSession:
        """Check if the CDP client is active.

        Returns:
            CDPSession: The CDP client.

        Raises:
            ValueError: If the CDP client is not active.
        """
        if not self.cdp_client:
            msg = (
                "CDP Client is not initialized. "
                "We won't start the Playwright browser for you."
            )
            logger.error(msg)
            raise ValueError(msg)
        return self.cdp_client

    def _set_device(self, playwright: Playwright) -> dict[str, Any]:
        """Sets the device configuration for the browser.

        Args:
            playwright (Playwright): The Playwright instance.

        Returns:
            Dict[str, Any]: The device configuration.

        Raises:
            TypeError: If `playwright.devices` somehow dysfunctions
                and doesn't return a dict.
        """
        device = playwright.devices["Desktop Chrome HiDPI"]
        if not isinstance(device, dict):
            msg = "playwright.devices is not a dict, indicating a problem."
            raise TypeError(msg)
        device["viewport"] = {
            "width": self.viewport[0],
            "height": self.viewport[1],
        }
        device["device_scale_factor"] = self.device_scale_factor
        return device

    def _init_circumvention_measures(self) -> None:
        """Implements a variety of anti-circumvention measures.

        Returns:
            None

        Raises:
            ValueError: If the context is not initialized. This should
                never happen, though.
        """
        if not self.context:
            msg = "Context is not initialized."
            raise ValueError(msg)
        self.context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', "
            "{get: () => undefined})"
        )
        self.context.add_cookies(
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

    def draw_nodes(self, all_nodes: NodeInputClick) -> None:
        """Draws the nodes on the page.

        Args:
            all_nodes (NodeInputClick): The nodes to draw.

        Returns:
            None
        """
        # left, top, width, height
        bboxes_list = [node[0].bounds for node in all_nodes]

        def bbox_to_dict(
            bb: tuple[float | int, float | int, float | int, float | int],
        ) -> dict[str, int]:
            """Convert a bounding box to a dictionary.

            Essentially convert:

            `[808, 11, 102, 15]` to

            `{"left": 808, "top": 11, "width": 102, "height": 15}`

            Args:
                bb: The bounding box.

            Returns:
                The bounding box as a dictionary.

            Raises:
                ValueError: If the bounding box is not of length 4, or if
                    Playwright's page is not initialized.
            """
            return {
                "left": int(bb[0]),
                "top": int(bb[1]),
                "width": int(bb[2]),
                "height": int(bb[3]),
            }

        bboxes: list[tuple[dict[str, list[dict[str, int]]], int]] = []
        for i, item in enumerate(bboxes_list):
            if item is None or len(item) != 4:  # noqa: PLR2004
                msg = f"We have a problem with our bboxes list:{bboxes_list}"
                logger.error(msg)
                raise ValueError(msg)
            rect_object = {"rects": [bbox_to_dict(item)]}
            bboxes.append((rect_object, i))
        # Get this file folder
        folder = Path(__file__).parent
        with Path.open(Path(f"{folder}/mark_page.js")) as f:
            mark_page_script = f.read()
        pw_page = self._check_active_pw_page()
        pw_page.evaluate(mark_page_script)
        for _ in range(10):
            try:
                pw_page.evaluate("unmarkPage()")
                pw_page.evaluate(f"boundBoxIter({json.dumps(bboxes)})")
                break
            except Exception as e:  # noqa: BLE001
                # May be loading...
                logger.debug(f"{e}, no big deal, we'll wait 3 more seconds")
                # sleep for 3 seconds
                time.sleep(3)

    def start(self) -> None:
        """Starts the browser instance.

        Returns:
            None
        """
        if not self.playwright:
            self.playwright = sync_playwright().start()
        self.instance = self.playwright.chromium.launch(headless=self.headless)
        device = self._set_device(self.playwright)
        self.context = self.instance.new_context(**device)
        self._init_circumvention_measures()
        self.pw_page = self.context.new_page()
        self.cdp_client = self.context.new_cdp_session(self.pw_page)
        self.active = True

    def close(self) -> None:
        """Closes the browser instance.

        Returns:
            None
        """
        if self.instance:
            self.instance.close()
        self.active = False

    def wait_for_load(
        self,
        soft_timeout: float = 0,
        stability_threshold: float = 0.5,
    ) -> None:
        """Waits for the page to load.

        Args:
            soft_timeout (float): The soft timeout.
            stability_threshold (float): The stability threshold.

        Returns:
            None

        Raises:
            ValueError: If the CDP client is not initialized.
        """
        cdp_client = self._check_active_cdp_client()
        dom: dict[str, Any] = {}
        dt = self.time_delta
        stable_time: float = 0.0
        if soft_timeout == 0:
            soft_timeout = self.soft_timeout
        logger.info("Waiting for page to load...")
        logger.debug(
            f"Hard timeout: {self.playwright_timeout}s; "
            f"Soft timeout: {soft_timeout}s; "
            f"Time delta: {dt*1000}ms; "
            f"iterations: {soft_timeout // dt}"
        )
        start_time = time.time()
        for _ in range(int(soft_timeout / dt)):
            if time.time() - start_time > soft_timeout:
                logger.debug("Timeout reached.")
                break
            new_dom = cdp_client.send(
                "DOMSnapshot.captureSnapshot",
                {
                    "computedStyles": [],
                    "includeDOMRects": True,
                    "includePaintOrder": True,
                },
            )
            if new_dom == dom:
                stable_time += dt
            else:
                stable_time = 0
                logger.debug("DOM changed, resetting the clock...")

            if stable_time >= stability_threshold:
                break

            time.sleep(dt)
            dom = new_dom
        logger.info("Loading complete.")

    def goto(self, url: str) -> None:
        """Go to a URL.

        Args:
            url (str): The URL to go to.

        Returns:
            None
        """
        pw_page = self._check_active_pw_page()
        pw_page.goto(url=url, timeout=self.playwright_timeout * 1000)
        self.cdp_client = pw_page.context.new_cdp_session(pw_page)
        self.wait_for_load()
        self.page_info = self.crawl()

    def screenshot_w_b64(self) -> tuple[Image.Image, str]:
        """Take a screenshot of the page and return it as a base64 string.

        Returns:
            tuple[Image.Image, str]: The screenshot and the base64 string.
        """
        pw_page = self._check_active_pw_page()
        s_shot, s_shot_b64 = get_screenshots(pw_page)

        return s_shot, s_shot_b64

    def crawl(self) -> PageInfo:
        """Crawl the page and return the page information.

        Returns:
            PageInfo: The page information.

        Raises:
            ValueError: If the Playwright page or CDP client is not active.
        """
        pw_page = self._check_active_pw_page()
        cdp_client = self._check_active_cdp_client()
        self.page_number += 1
        screenshot, screenshot_b64 = self.screenshot_w_b64()
        dom = get_chrome_dom(cdp_client)
        if os.environ.get("CONATUS_MODE") == "replay":
            self.save_dom(dom)
        title = get_page_title(dom)
        url = get_page_url(dom)
        width = pw_page.evaluate("window.screen.width")
        nodes, input_elements, clickable_elements, elements_count = (
            create_all_dom_nodes(dom, width)
        )
        self.last_html = pw_page.content()
        # TODO (lemeb): Remove references to files, and move it to something
        # more stable
        # CTUS-4
        if os.environ.get("CONATUS_MODE") == "replay":
            self.save_html()
        return PageInfo(
            screenshot=screenshot,
            screenshot_b64=screenshot_b64,
            title=title,
            url=url,
            nodes=nodes,
            input_elements=input_elements,
            clickable_elements=clickable_elements,
        )

    def scroll(self, direction: str) -> None:
        """Scroll the page.

        By default, it scrolls the entire viewport. And it only scrolls
        vertically.

        Args:
            direction (str): The direction to scroll in.

        Returns:
            None
        """
        pw_page = self._check_active_pw_page()
        height = self.viewport[1]
        if direction == "up":
            pw_page.mouse.wheel(delta_x=0, delta_y=-height)
        elif direction == "down":
            pw_page.mouse.wheel(delta_x=0, delta_y=height)
        else:
            msg = f"Invalid direction: {direction}"
            logger.error(msg)
            raise ValueError(msg)
        self.wait_for_load()
        self.page_info = self.crawl()

    def get_artifacts_folder(self) -> Path:
        """Get the artifacts folder, and create it if it doesn't exist.

        Might be deprecated in the future, as we move to a more stable
        API with `RecipeOut`.

        Returns:
            Path: The artifacts folder.
        """
        runs_folder = os.environ.get("RUNS_FOLDER")
        run_id = os.environ.get("RUN_ID")
        if not runs_folder or not run_id:
            msg = (
                f"Runs folder ({runs_folder}) and/or "
                f"run ID ({run_id}) not set."
            )
            logger.error(msg)
            raise ValueError(msg)
        artifacts_folder = Path(Path(runs_folder) / Path(run_id) / "artifacts")
        Path(artifacts_folder).mkdir(parents=True, exist_ok=True)
        return artifacts_folder

    def save_html(self) -> None:
        """Save the HTML content of the page.

        This is useful for replaying the page later on.

        Assumes that the environment variables `RUNS_FOLDER`
        and `RUN_ID` are set.
        """
        artifacts_folder = self.get_artifacts_folder()
        with Path.open(
            Path(f"{artifacts_folder}/page_{self.page_number}.html"), "w"
        ) as file:
            if not self.last_html:
                msg = "Last HTML is not set."
                logger.error(msg)
                raise ValueError(msg)
            file.write(self.last_html)

    def save_dom(
        self,
        dom: ChromeDOM,
        *,
        save_raw: bool = True,
        file_name: Path | None = None,
    ) -> None:
        """Save the DOM of the page.

        This is useful for debugging purposes.

        Assumes that the environment variables `RUNS_FOLDER`
        and `RUN_ID` are set.

        Args:
            dom (ChromeDOM): The DOM to save.
            save_raw (bool): Whether to save the raw JSON data.
            file_name (Path): The file name to save the DOM to.
        """
        if not file_name:
            artifacts_folder = self.get_artifacts_folder()
            file_name = Path(f"{artifacts_folder}/dom_{self.page_number}.json")
        if save_raw:
            j = json.dumps(dom.raw_dom)
        else:
            j = dom.model_dump_json(indent=4)
        with Path.open(Path(file_name), "w") as file:
            file.write(j)


def get_input_click_nodes(page_info: PageInfo) -> NodeInputClick:
    """Get the input and clickable nodes from a page.

    Args:
        page_info (PageInfo): The page information.

    Returns:
    NodeInputClick: The input and clickable nodes.
    """
    input_elements = page_info.input_elements
    clickable_elements = page_info.clickable_elements
    all_elements = []
    node_to_add = None
    for i in input_elements.keys() | clickable_elements.keys():
        inputable, clickable = False, False
        if i in input_elements:
            node_to_add = input_elements[i]
            inputable = True
        if i in clickable_elements:
            node_to_add = clickable_elements[i]
            clickable = True
        if not node_to_add:
            msg = "Node to add is not set."
            logger.error(msg)
            raise ValueError(msg)
        all_elements.append((node_to_add, inputable, clickable))
    return all_elements


def html_description_for_llm(all_nodes: NodeInputClick) -> str:
    """Returns a string representation of the nodes optimized for LLMs.

    Alternative to the approach in Globot. See `DOMNode.__repr__` for
    more information.

    Args:
        all_nodes (NodeInputClick): The nodes to describe.

    Returns:
        str: The string representation of the nodes.
    """
    s = ""
    for i, (node, inputable, clickable) in enumerate(all_nodes):
        s += f"<node id={i} clickable={clickable} inputable={inputable}>\n"
        s += f"- ID: {node.attributes.get('id', 'N/A')}\n"
        s += f"- On Click: {node.attributes.get('onclick', 'N/A')}\n"
        s += f"- Attributes: {node.readable_attributes}\n"
        s += f"- HTML: {node!r}\n"
        s += "------\n"
    return s
