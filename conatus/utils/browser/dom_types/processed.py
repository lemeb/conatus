"""Processed DOM type.

XXXXXX
"""

# TODO (lemeb): Description of the class
# CTUS-28

import typing

from playwright.sync_api._generated import Page as PWPage
from pydantic import BaseModel

from conatus.utils.browser.dom_types.chrome import ChromeDOM
from conatus.utils.browser.dom_types.nodes import DOMNode
from conatus.utils.browser.processing.dom import (
    _get_interactive_elements,
)

if typing.TYPE_CHECKING:  # pragma: no cover
    from conatus.utils.browser.page import Page


class ProcessedDOM(BaseModel):
    """Processed DOM type.

    Attributes:
        nodes: Nodes in the DOM.
        root_node: Root node of the DOM.
        input_elements: Input elements in the DOM.
        clickable_elements: Clickable elements in the DOM.
        elements_count: Number of elements that are either clickable or
            inputable in the DOM.
        title: Title of the web page.
        url: URL of the web page.
    """

    nodes: list[DOMNode]
    root_node: DOMNode
    input_elements: dict[int, DOMNode]
    clickable_elements: dict[int, DOMNode]
    elements_count: int
    page_title: str
    page_url: str

    @staticmethod
    def from_chrome_dom(chrome_dom: ChromeDOM, width: float) -> "ProcessedDOM":
        """Create a `ProcessedDOM` object from a `ChromeDOM` object.

        ```python
        from conatus.utils.browser.processing.dom import (
            _example_chrome_dom_inputtypes
        )
        from conatus.utils.browser.dom_types.processed import ProcessedDOM

        inputtypes_dom = _example_chrome_dom_inputtypes()
        inputtypes_dom_width = 1100
        processed_dom = ProcessedDOM.from_chrome_dom(
            inputtypes_dom, inputtypes_dom_width
        )
        assert processed_dom.page_title == "Input Type Sandbox"
        assert len(processed_dom.input_elements) == 2
        assert len(processed_dom.clickable_elements) == 6
        assert processed_dom.elements_count == 6
        ```

        Args:
            chrome_dom: The `ChromeDOM` object.
            width: The width of the page. We need it to calculate the bounds
                of the nodes.

        Returns:
            The `ProcessedDOM` object.
        """
        page_title = chrome_dom.page_title
        page_url = chrome_dom.page_url
        nodes = chrome_dom.process_nodes(width)
        root_node = nodes[0]
        if root_node.bounds is None:
            err = "Root node bounds is None."
            raise ValueError(err)
        input_elements, clickable_elements, elements_count = (
            _get_interactive_elements(root_node, root_node.bounds)
        )
        return ProcessedDOM(
            nodes=nodes,
            root_node=root_node,
            input_elements=input_elements,
            clickable_elements=clickable_elements,
            page_title=page_title,
            page_url=page_url,
            elements_count=elements_count,
        )

    @staticmethod
    def from_page(page: "PWPage | Page") -> "ProcessedDOM":
        """Create a `ProcessedDOM` object from a Page.

        ```python
        from conatus.utils.browser import Browser
        from conatus.utils.browser.dom_types.processed import ProcessedDOM

        url = "https://example.com"

        browser = Browser()
        browser.goto(url)
        page = browser.page
        processed_dom = ProcessedDOM.from_page(page)
        ```

        Args:
            page: The Page object (either a Playwright Page or a Conatus Page).

        Returns:
            The `ProcessedDOM` object.
        """
        pw_page = page if isinstance(page, PWPage) else page.pw_page
        width = pw_page.evaluate("window.screen.width")
        chrome_dom = ChromeDOM.from_page(pw_page)
        return ProcessedDOM.from_chrome_dom(chrome_dom, width)
