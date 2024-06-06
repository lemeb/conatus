"""Utilities to process the DOM.

This module is to be used in conjunction with the variety of modules in the
`conatus.utils.browser.dom_types` package:

* [`nodes`](nodes.md): Contains the `NodeRef` and `DOMNode` classes.
* [`chrome_types`](chrome.md): Contains the various classes that are
  are representation of the data we get from the Chrome DevTools Protocol.

The functions in this module belong to a few categories:

* **Acquire the Chrome DOM**: Functions to get the Chrome DOM from the browser
  or a JSON file (which is useful for testing). We differentiate the raw Chrome
  snapshot (which is a dictionary) from the [Chrome DOM](chrome.md) (which is a
  collection of Pydantic classes).

* **Retrieve information from the Chrome DOM**: Functions to get information
  from the DOM, such as the title, URL, device pixel ratio, or the elements in
  the DOM that can be inputted or clicked. There are sometimes equivalent
  functions in the `Browser` class if you don't want to manipulate the DOM
  directly. Under the hood, the `Browser` class uses these functions.

* **Create DOM nodes**: Functions to create the list of [`DOMNode`s](
  nodes.md#conatus.utils.browser.dom_types.nodes.DOMNode) from the Chrome DOM
  snapshot.

Visually, the process of getting from a raw Chrome snapshot to a clean list
of `DOMNode`s is as follows:

![How the DOM is processed](../../NarrativeSlides/NarrativeSlides.034.jpeg)

"""

# TODO (lemeb): Implement `age_title` and `get_page_url` in the `Browser`
# class.
# CTUS-26

from pathlib import Path

from conatus.utils.browser.dom_types.chrome import (
    ChromeDOM,
    ChromeDOMDocument,
    ChromeDOMLayout,
    ChromeDOMNodeData,
)
from conatus.utils.browser.dom_types.html_elements import (
    CLICKABLE_ELEMENTS,
    INPUT_ELEMENTS,
)
from conatus.utils.browser.dom_types.nodes import BoundsType, DOMNode

#############################################
# Acquire the ChromeDOM                     #
#############################################


def _example_chrome_dom() -> ChromeDOM:
    """Get an example Chrome DOM."""
    this_directory = Path(__file__).parent
    file = this_directory / "../../../../tests/fixtures/example.com_dom.json"
    return ChromeDOM.from_json(file)


def _example_chrome_dom_inputtypes() -> ChromeDOM:
    """Get an example Chrome DOM with input and clickable elements."""
    this_directory = Path(__file__).parent
    file = this_directory / "../../../../tests/fixtures/inputtypes.com_dom.json"
    return ChromeDOM.from_json(file)


#############################################
# Get DOM elements                          #
#############################################


def _get_interactive_elements(
    node: DOMNode, root_bounds: BoundsType
) -> tuple[dict[int, DOMNode], dict[int, DOMNode], int]:
    """Get interactive elements in the DOM.

    Interactive elements are elements that can be clicked or inputted into.
    Under the hood, we call a recursive function to find these elements.

    Args:
        node: DOM node.
        root_bounds: Bounds of the root node.

    Returns:
        `input_elements`: Input elements in the DOM.
        `clickable_elements`: Clickable elements in the DOM.
        `count`: Count of the elements.
    """
    return _rec_find_interactive_elements(node, root_bounds)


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

    inputable = node.node_name in INPUT_ELEMENTS or node.input_value is not None

    visible = node.on_screen(
        root_bounds
    ) and "visibility: hidden" not in node.attributes.get("style", "")

    if visible and (clickable or inputable):
        # TODO (lemeb): Small gap in coverage: could we actually get inputable
        # elements that are not actually clickable?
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
            _rec_find_interactive_elements(
                child, root_bounds, clickable_elements, input_elements, count
            )
        )

    return input_elements, clickable_elements, count


#############################################
# Create all DOM nodes                      #
#############################################


def _get_dom_categories(
    dom: ChromeDOM,
) -> tuple[list[str], ChromeDOMDocument, ChromeDOMLayout, ChromeDOMNodeData]:
    """From a 'raw' Chrome snapshot, get the different categories of the DOM.

    Args:
        dom (conatus.utils.browser.dom_types.chrome.ChromeDOM): DOM of the page.

    Returns:
        A tuple containing the following:
            - `dom_strings`: Strings in the DOM.
            - `document`: Document of the DOM.
            - `dom_layout`: Layout of the DOM.
            - `dom_nodes`: Nodes in the DOM.

    """
    # TODO (lemeb): We only use the first document. Should we be more flexible?
    # CTUS-24

    dom_strings: list[str] = dom.strings
    document: ChromeDOMDocument = dom.document
    dom_layout: ChromeDOMLayout = document.layout
    dom_nodes: ChromeDOMNodeData = document.nodes
    return dom_strings, document, dom_layout, dom_nodes


def create_all_dom_nodes(
    dom: ChromeDOM, width: float
) -> tuple[list[DOMNode], dict[int, DOMNode], dict[int, DOMNode], int]:
    """Create all DOM nodes.

    Args:
        dom: DOM of the page.
        width: The width of the page (generally obtained through Playwright's
            Page object).

    ```python
    from conatus.utils.browser.processing.dom import create_all_dom_nodes
    from conatus.utils.browser.processing.dom import (
        _example_chrome_dom_inputtypes
    )

    inputtypes_dom = _example_chrome_dom_inputtypes()
    inputtypes_dom_width = 1100

    nodes, input_elements, clickable_elements, elements_count = (
        create_all_dom_nodes(inputtypes_dom, inputtypes_dom_width)
    )
    assert len(nodes) == 198
    assert len(input_elements) == 2
    assert len(clickable_elements) == 6
    assert elements_count == 6
    ```

    Returns:
        `nodes`: List of DOM nodes.
        `input_elements`: Input elements in the DOM.
        `clickable_elements`: Clickable elements in the DOM.
        `elements_count`: Count of the elements.

    Raises:
        ValueError: If the root node bounds is None.
    """
    dom_strings, _, dom_layout, dom_nodes = _get_dom_categories(dom)
    nodes = dom.process_nodes(width)
    root_node = nodes[0]
    if root_node.bounds is None:
        err = "Root node bounds is None."
        raise ValueError(err)
    input_elements, clickable_elements, elements_count = (
        _get_interactive_elements(root_node, root_node.bounds)
    )
    return nodes, input_elements, clickable_elements, elements_count
