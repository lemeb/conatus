"""Processed DOM type.

**🐴 Our DOM workhorse**: As explained on our [`Browser` concept page](
../../explanation/browser.md), [`ProcessedDOM`](
processed.md#conatus_browser.browser.dom.processed.ProcessedDOM) is the class
you will want to use if you want to build actions that leverage the DOM in its
entirety.

* The other workhorse is [`DOMNode`](
  nodes.md#conatus_browser.browser.dom.nodes.DOMNode), which is the class you
  will want to use if you want to build actions that leverage individual nodes
  in the DOM.

* This class is not the raw representation of the DOM that we get from Chrome,
  but a cleaned-up version of it.

* Or to put it more visually:
  ![How the DOM is processed](../../NarrativeSlides/NarrativeSlides.034.jpeg)

## Two ways to get a `ProcessedDOM` object

You can get a `ProcessedDOM` object either:

* from a `ChromeDOM` object ([`from_chrome_dom`](
processed.md#conatus_browser.browser.dom.processed.ProcessedDOM.from_chrome_dom))

* or from a `Page` object ([`from_page`](
processed.md#conatus_browser.browser.dom.processed.ProcessedDOM.from_page)).

    * `Page` can be either a [Playwright Page](
    https://playwright.dev/python/docs/pages) or a Conatus [`Page`](
    page.md#conatus_browser.browser.page.Page).

```python
from conatus_browser.browser.dom.processed import ProcessedDOM

# Example 1: From a Page object
# from conatus_browser.browser import Browser
# url = "https://example.com"
# browser = Browser()
# browser.goto(url)
# page = browser.page
# processed_dom = ProcessedDOM.from_page(page)

# Example 2: From a ChromeDOM object
from conatus_browser.browser.dom.fixtures import example_chrome_dom_inputtypes
inputtypes_dom = example_chrome_dom_inputtypes()
width = 1100
processed_dom = ProcessedDOM.from_chrome_dom(inputtypes_dom, width)
assert processed_dom.page_title == "Input Type Sandbox"
```

## Additional references

* [**API: Chrome DOM**](chrome.md): The Chrome DOM classes, which this class
  is derived from.
* [**API: DOM nodes**](nodes.md): The `DOMNode` class, which you will want to
  use in conjunction with this class.

"""
# pyright: reportImportCycles=false

import typing

from conatus_common.logger import logger
from conatus_common.run_async import run_async
from playwright.async_api import Page as PWPage
from pydantic import BaseModel

from conatus_browser.browser.dom.chrome import ChromeDOM
from conatus_browser.browser.dom.html_elements import (
    CLICKABLE_ELEMENTS,
    INPUT_ELEMENTS,
)
from conatus_browser.browser.dom.nodes import BoundsType, DOMNode

if typing.TYPE_CHECKING:  # pragma: no cover
    from conatus_browser.browser.page import Page


class ProcessedDOM(BaseModel):
    """Processed DOM type.

    Attributes:
        nodes: Nodes in the DOM.
        root_node: Root node of the DOM.
        input_elements: Input elements in the DOM.
        clickable_elements: Clickable elements in the DOM.
        elements_count: Number of elements that are either clickable or
            inputable in the DOM.
        page_title: Title of the web page.
        page_url: URL of the web page.
        scroll_position: Scroll position of the page.
    """

    nodes: list[DOMNode]
    root_node: DOMNode
    input_elements: dict[int, DOMNode]
    clickable_elements: dict[int, DOMNode]
    elements_count: int
    page_title: str
    page_url: str
    scroll_position: tuple[int, int]

    # TODO(lemeb): Move this method to `DOMNode`
    # CTUS-29

    @staticmethod
    def get_interactive_elements(
        nodes: list[DOMNode],
        scroll_position: tuple[int, int],
    ) -> tuple[dict[int, DOMNode], dict[int, DOMNode], int]:
        """Get interactive elements from a list of DOM nodes.

        Interactive elements are elements that can be clicked or inputted into.
        Under the hood, we call a recursive function to find these elements.

        ```python
        from conatus_browser.browser.dom.fixtures import (
            example_chrome_dom_inputtypes
        )
        from conatus_browser.browser.dom.processed import ProcessedDOM

        inputtypes_dom = example_chrome_dom_inputtypes()
        width = 1100
        nodes = inputtypes_dom.process_nodes(width)
        device_pixel_ratio = inputtypes_dom.get_device_pixel_ratio(width)
        scroll_position = (
            int(inputtypes_dom.document.scroll_offset_x / device_pixel_ratio),
            int(inputtypes_dom.document.scroll_offset_y / device_pixel_ratio),
        )
        input_elements, clickable_elements, elements_count = (
            ProcessedDOM.get_interactive_elements(nodes, scroll_position)
        )
        assert len(input_elements) == 2
        assert len(clickable_elements) == 6
        assert elements_count == 6
        ```

        Args:
            nodes: The list of DOM nodes.
            scroll_position: The scroll position of the page.

        Returns:
            `input_elements`: Input elements in the DOM.
            `clickable_elements`: Clickable elements in the DOM.
            `count`: Count of the elements.

        Raises:
            ValueError: If there are no bounds in the root node (which
                probably indicates a bug on Chrome's side.)
        """
        root = nodes[0]
        if root.bounds is None:
            err = "Root node bounds is None."
            raise ValueError(err)
        logger.debug(f"Root bounds: {root.bounds}")
        screen_bounds = (
            root.bounds[0] + scroll_position[0],
            root.bounds[1] + scroll_position[1],
            root.bounds[2] + scroll_position[0],
            root.bounds[3] + scroll_position[1],
        )
        logger.debug(f"Screen bounds: {screen_bounds}")
        return ProcessedDOM._rec_find_interactive_elements(root, screen_bounds)

    @staticmethod
    def _rec_find_interactive_elements(
        node: DOMNode,
        screen_bounds: BoundsType,
        clickable_elements: dict[int, DOMNode] | None = None,
        input_elements: dict[int, DOMNode] | None = None,
        count: int = 0,
    ) -> tuple[dict[int, DOMNode], dict[int, DOMNode], int]:
        """See `_get_interactive_elements` for more information.

        Args:
            node: The node to find interactive elements in.
            screen_bounds: The bounds of the screen.
            clickable_elements: The clickable elements.
            input_elements: The input elements.
            count: The count of the elements.

        Returns:
            The input elements, the clickable elements, and the count
            of the set of these elements.
        """
        if clickable_elements is None:
            clickable_elements = {}
        if input_elements is None:
            input_elements = {}
        # TODO(lemeb): Move the detection of elements to what the ChromeDOM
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
            screen_bounds
        ) and "visibility: hidden" not in node.attributes.get("style", "")

        if visible and (clickable or inputable):
            # TODO(lemeb): Small gap in coverage: could we actually get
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
                    screen_bounds,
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
        from conatus_browser.browser.dom.fixtures import (
            example_chrome_dom_inputtypes
        )
        from conatus_browser.browser.dom.processed import ProcessedDOM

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
        device_pixel_ratio = chrome_dom.get_device_pixel_ratio(width)
        scroll_position = (
            int(chrome_dom.document.scroll_offset_x / device_pixel_ratio),
            int(chrome_dom.document.scroll_offset_y / device_pixel_ratio),
        )
        input_elements, clickable_elements, elements_count = (
            ProcessedDOM.get_interactive_elements(nodes, scroll_position)
        )
        return ProcessedDOM(
            nodes=nodes,
            root_node=root_node,
            input_elements=input_elements,
            clickable_elements=clickable_elements,
            page_title=page_title,
            page_url=page_url,
            elements_count=elements_count,
            scroll_position=scroll_position,
        )

    @classmethod
    async def from_page_async(cls, page: "PWPage | Page") -> "ProcessedDOM":
        """Create a `ProcessedDOM` from a Page (either Playwright or Conatus).

        _Note_: The expected type for a Playwright page is
        `playwright.async_api._generated.Page`.

        Args:
            page: The Page object (either a Playwright Page or a Conatus Page).

        Returns:
            The `ProcessedDOM` object.
        """
        pw_page = page if isinstance(page, PWPage) else page.pw_page
        width = await pw_page.evaluate("window.screen.width")  # pyright: ignore[reportAny]
        width = width if isinstance(width, float | int) else 1000
        chrome_dom = await ChromeDOM.from_page_async(pw_page)
        return ProcessedDOM.from_chrome_dom(chrome_dom, width)

    @classmethod
    def from_page(cls, page: "PWPage | Page") -> "ProcessedDOM":
        """Create a `ProcessedDOM` from a Page (either Playwright or Conatus).

        ```python
        from conatus_browser.browser import Browser
        from conatus_browser.browser.dom.processed import ProcessedDOM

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
        loop = page._loop if isinstance(page, PWPage) else page.pw_page._loop  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        return run_async(cls.from_page_async(page), loop=loop)  # pyright: ignore[reportAny]
