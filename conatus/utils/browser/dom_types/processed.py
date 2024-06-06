"""Processed DOM type.

XXXXXX
"""

# TODO (lemeb): Description of the class
# CTUS-28

import typing

from playwright.sync_api._generated import Page as PWPage
from pydantic import BaseModel

from conatus.utils.browser.dom_types.chrome import ChromeDOM
from conatus.utils.browser.dom_types.html_elements import (
    CLICKABLE_ELEMENTS,
    INPUT_ELEMENTS,
)
from conatus.utils.browser.dom_types.nodes import BoundsType, DOMNode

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
    def get_interactive_elements(
        nodes: list[DOMNode],
    ) -> tuple[dict[int, DOMNode], dict[int, DOMNode], int]:
        """Get interactive elements from a list of DOM nodes.

        Interactive elements are elements that can be clicked or inputted into.
        Under the hood, we call a recursive function to find these elements.

        ```python
        from conatus.utils.browser.dom_types.fixtures import (
            example_chrome_dom_inputtypes
        )
        from conatus.utils.browser.dom_types.processed import ProcessedDOM

        inputtypes_dom = example_chrome_dom_inputtypes()
        width = 1100
        nodes = inputtypes_dom.process_nodes(width)
        input_elements, clickable_elements, elements_count = (
            ProcessedDOM.get_interactive_elements(nodes)
        )
        assert len(input_elements) == 2
        assert len(clickable_elements) == 6
        assert elements_count == 6
        ```

        Args:
            nodes: The list of DOM nodes.

        Returns:
            `input_elements`: Input elements in the DOM.
            `clickable_elements`: Clickable elements in the DOM.
            `count`: Count of the elements.
        """
        root = nodes[0]
        if root.bounds is None:
            err = "Root node bounds is None."
            raise ValueError(err)
        return ProcessedDOM._rec_find_interactive_elements(root, root.bounds)

    @staticmethod
    def _rec_find_interactive_elements(
        node: DOMNode,
        root_bounds: BoundsType,
        clickable_elements: dict[int, DOMNode] | None = None,
        input_elements: dict[int, DOMNode] | None = None,
        count: int = 0,
    ) -> tuple[dict[int, DOMNode], dict[int, DOMNode], int]:
        """See `_get_interactive_elements` for more information."""
        if clickable_elements is None:
            clickable_elements = {}
        if input_elements is None:
            input_elements = {}
        # TODO (lemeb): Move the detection of elements to what the ChromeDOM
        # snapshot actually says.
        # CTUS-5
        clickable = (
            node.node_name in CLICKABLE_ELEMENTS
            and node.is_clickable
            and node.center is not None
        ) or (node.node_name == "input" and node.is_clickable)

        inputable = (
            node.node_name in INPUT_ELEMENTS or node.input_value is not None
        )

        visible = node.on_screen(
            root_bounds
        ) and "visibility: hidden" not in node.attributes.get("style", "")

        if visible and (clickable or inputable):
            # TODO (lemeb): Small gap in coverage: could we actually get
            # inputable elements that are not actually clickable?
            # CTUS-6
            # CTUS-14
            if clickable:  # pragma: no branch
                clickable_elements[count] = node
            if inputable:
                input_elements[count] = node
            node.llm_id = count
            count += 1

        for child in node.children:
            input_elements, clickable_elements, count = (
                ProcessedDOM._rec_find_interactive_elements(
                    child,
                    root_bounds,
                    clickable_elements,
                    input_elements,
                    count,
                )
            )

        return input_elements, clickable_elements, count

    @staticmethod
    def from_chrome_dom(chrome_dom: ChromeDOM, width: float) -> "ProcessedDOM":
        """Create a `ProcessedDOM` object from a `ChromeDOM` object.

        ```python
        from conatus.utils.browser.dom_types.fixtures import (
            example_chrome_dom_inputtypes
        )
        from conatus.utils.browser.dom_types.processed import ProcessedDOM

        inputtypes_dom = example_chrome_dom_inputtypes()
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
        input_elements, clickable_elements, elements_count = (
            ProcessedDOM.get_interactive_elements(nodes)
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
