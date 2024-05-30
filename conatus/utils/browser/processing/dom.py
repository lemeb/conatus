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

# TODO (lemeb): Implement `get_page_title` and `get_page_url` in the `Browser`
# class.
# CTUS-26

import json
import os
from pathlib import Path
from typing import Any

from playwright.sync_api._generated import (
    CDPSession,
)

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
from conatus.utils.browser.dom_types.nodes import BoundsType, DOMNode, NodeRef

#############################################
# Acquire the ChromeDOM                     #
#############################################


def _example_chrome_dom() -> ChromeDOM:
    """Get an example Chrome DOM."""
    this_directory = Path(__file__).parent
    file = this_directory / "../../../../tests/fixtures/example.com_dom.json"
    return get_chrome_dom_from_json(file)


def _example_chrome_dom_inputtypes() -> ChromeDOM:
    """Get an example Chrome DOM with clickable and inputable elements."""
    this_directory = Path(__file__).parent
    file = this_directory / "../../../../tests/fixtures/inputtypes.com_dom.json"
    return get_chrome_dom_from_json(file)


def get_chrome_dom(client: CDPSession) -> ChromeDOM:
    """Get the Chrome DOM snapshot of the page.

    ```python
    from conatus.utils.browser import Browser
    from conatus.utils.browser.processing.dom import get_chrome_dom

    browser = Browser()
    browser.goto("https://example.com")
    dom = get_chrome_dom(browser.page.cdp_session)
    assert dom.strings[dom.documents[0].title] == "Example Domain"
    ```

    Args:
        client (playwright.sync_api._generated.CDPSession): CDPSession object.

    Returns:
        ChromeDOM: Chrome DOM of the page.
    """
    raw_dom = get_chrome_dom_snapshot(client)
    return get_chrome_dom_from_snapshot(raw_dom)


def get_chrome_dom_from_json(path: Path | str) -> ChromeDOM:
    """Get the Chrome DOM snapshot of the page from a JSON file.

    ```python
    from conatus.utils.browser.processing.dom import get_chrome_dom_from_json

    file = "tests/fixtures/example.com_dom.json"
    dom = get_chrome_dom_from_json(file)
    assert dom.strings[dom.documents[0].title] == "Example Domain"
    ```

    Args:
        path (Path): Path to the JSON file.

    Returns:
        ChromeDOM: Chrome DOM of the page.
    """
    path = path if isinstance(path, Path) else Path(path)
    with Path.open(path) as f:
        raw_dom = json.load(f)
    return get_chrome_dom_from_snapshot(raw_dom)


def get_chrome_dom_from_snapshot(raw_dom: dict[str, Any]) -> ChromeDOM:
    """Get the Chrome DOM snapshot of the page from a raw DOM.

    ```python
    import json
    from conatus.utils.browser.processing.dom import (
        get_chrome_dom_from_snapshot
    )

    file = "tests/fixtures/example.com_dom.json"
    raw_dom = json.load(open(file))
    dom = get_chrome_dom_from_snapshot(raw_dom)
    assert dom.strings[dom.documents[0].title] == "Example Domain"
    ```


    Args:
        raw_dom (dict): Raw Chrome DOM of the page.

    Returns:
        ChromeDOM: Chrome DOM of the page.
    """
    return ChromeDOM(
        documents=raw_dom["documents"],
        strings=raw_dom["strings"],
        raw_dom=raw_dom,
    )


def get_chrome_dom_snapshot(client: CDPSession) -> dict[str, Any]:
    """Get the raw Chrome DOM snapshot of the page.

    ```python
    from conatus.utils.browser import Browser
    from conatus.utils.browser.processing.dom import get_chrome_dom_snapshot

    browser = Browser()
    browser.goto("https://example.com")
    raw_dom = get_chrome_dom_snapshot(browser.page.cdp_session)
    title_ptr = raw_dom["documents"][0]["title"]
    assert raw_dom["strings"][title_ptr] == "Example Domain"
    ```

    Args:
        client: CDPSession object.

    Returns:
        dict: Raw Chrome DOM of the page.
    """
    return client.send(
        "DOMSnapshot.captureSnapshot",
        {
            "computedStyles": [],
            "includeDOMRects": True,
            "includePaintOrder": True,
        },
    )


#############################################
# Get DOM elements                          #
#############################################


def get_page_title(dom: ChromeDOM) -> str:
    """Get the title of the page.

    ```python
    from conatus.utils.browser.processing.dom import (
        _example_chrome_dom, get_page_title
    )

    dom = _example_chrome_dom()
    assert get_page_title(dom) == "Example Domain"
    ```

    Args:
        dom (conatus.utils.browser.dom_types.chrome.ChromeDOM): DOM of the page.

    Returns:
        str: Title of the page.
    """
    return dom.strings[dom.documents[0].title]


def get_page_url(dom: ChromeDOM) -> str:
    """Get the URL of the page.

    ```python
    from conatus.utils.browser.processing.dom import (
        _example_chrome_dom, get_page_url
    )
    dom = _example_chrome_dom()
    assert get_page_url(dom) == "https://example.com/"
    ```

    Args:
        dom (conatus.utils.browser.dom_types.chrome.ChromeDOM): DOM of the page.

    Returns:
        str: URL of the page.
    """
    return dom.strings[dom.documents[0].documentURL]


def get_device_pixel_ratio(width: float, dom_layout: ChromeDOMLayout) -> float:
    """Get the device pixel ratio of the page.

    The device pixel ratio is the ratio between two types of pixels: CSS pixels
    and device pixels. Playwright knows the device pixels, and the Chrome DOM
    snapshot knows the CSS pixels. By reconciling the two, we can get the
    device pixel ratio.

    ```python
    from conatus.utils.browser.processing.dom import (
        _example_chrome_dom, get_device_pixel_ratio
    )

    dom = _example_chrome_dom()
    width = 1100
    dom_layout = dom.documents[0].layout
    assert get_device_pixel_ratio(width, dom_layout) == 2.0
    ```

    Args:
        width: The actual width of the page (generally obtained by Playwright's
            Page object).
        dom_layout: Layout of the DOM, which will contain the screen bounds as
            laid out in the DOM.

    Returns:
        float: Device pixel ratio of the page.

    Raises:
        TypeError: If the height of the screen bounds is not an integer.
    """
    screen_bounds = dom_layout.bounds[0]
    return int(screen_bounds[2]) / width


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
    document: ChromeDOMDocument = dom.documents[0]
    dom_layout: ChromeDOMLayout = document.layout
    dom_nodes: ChromeDOMNodeData = document.nodes
    return dom_strings, document, dom_layout, dom_nodes


def _flip_layout_node_index(dom_layout: ChromeDOMLayout) -> dict[int, int]:
    """Create a flipped index of nodes that are in the layout.

    Initially, we get the node index from the layout. These are the nodes that
    are in the layout. Basically, that index, is something like:

    ```
    "layout": {
        "nodeIndex": [
            0,
            2
        ],
        "bounds": [
            [
                0,
                0,
                2200,
                1400
            ],
            [
                0,
                0,
                2200,
                787.75
            ]
        ]
    }
    ```

    This means that the first node in the layout is the node at index 0 in the
    DOM, and its bounds are `[0, 0, 2200, 1400]`.

    To make it easier to traverse the DOM, we flip the index. So, the flipped
    index would be `{0: 0, 2: 1}`.

    Args:
        dom_layout: Layout of the DOM.

    Returns:
        dict[int, int]: Flipped index of the node index.
    """
    return {v: k for k, v in enumerate(dom_layout.nodeIndex)}


def _flip_input_value_index(dom_nodes: ChromeDOMNodeData) -> dict[int, int]:
    """Create a flipped index of nodes that have input values.

    Initially, we get the input value from the nodes. These are the nodes that
    have input values. Basically, that index, is something like:

    ```
    "inputValue": {
        "index": [
            101,
            184
        ],
        "value": [
            -1,
            213
        ]
    }
    ```

    This means that the first node in the input value is the node at index 101
    in the DOM, and its value is -1. (We don't care about the value for now).

    To make it easier to traverse the DOM, we flip the index. So, the flipped
    index would be: `{101: 0, 184: 1}`.

    Args:
        dom_nodes: Nodes in the DOM.

    Returns:
        dict[int, int]: Flipped index of the input value.
    """
    return {v: k for k, v in enumerate(dom_nodes.inputValue.index)}


def _create_dom_nodes(  # noqa: PLR0913, C901
    # DEVELOPER NOTES
    # TODO (lemeb): Maybe it makes sense to create a class for these arguments
    # and pass that instead. Not sure.
    # CTUS-7
    # We could split this function into smaller functions, but
    # I'm not sure if that would make it more readable.
    dom_node_data: ChromeDOMNodeData,
    dom_layout: ChromeDOMLayout,
    dom_strings: list[str],
    layout_node_index: dict[int, int],
    input_value_node_index: dict[int, int],
    device_pixel_ratio: float,
    parent_node: DOMNode | None = None,
    index: int = 0,
    root_bounds: BoundsType = (0, 0, 0, 0),
) -> tuple[list[DOMNode], DOMNode]:
    """Create DOM nodes.

    Args:
        dom_node_data: Nodes in the DOM.
        dom_layout: Layout of the DOM.
        dom_strings: Strings in the DOM.
        layout_node_index: Flipped index of the node index.
        input_value_node_index: Flipped index of the input value.
        device_pixel_ratio: Device pixel ratio of the page.
        parent_node: Parent node of the DOM node. Defaults to None.
        index: Index of the DOM node. Defaults to 0.
        root_bounds: Bounds of the root node. Defaults to (0, 0, 0, 0).

    Returns:
        A tuple containing the following:
            - `nodes`: List of DOM nodes.
            - `node`: DOM node.
    """
    nodes = []
    bounds: BoundsType | None = None
    center, input_value = None, None
    is_clickable, option_selected, input_checked = False, False, False

    node_type = dom_node_data.nodeType[index]
    node_name = dom_strings[dom_node_data.nodeName[index]].lower()
    node_value = (
        dom_strings[dom_node_data.nodeValue[index]].strip()
        if dom_node_data.nodeValue[index] >= 0
        else None
    )
    attributes: dict[str, str] = {}
    attrs = dom_node_data.attributes[index]
    for att1, att2 in zip(attrs[::2], attrs[1::2], strict=False):
        attributes[dom_strings[att1]] = dom_strings[att2]
    identifying_attributes = {
        k: v
        for k, v in attributes.items()
        if k in ["id", "class", "name", "type", "value"]
    }
    if index in layout_node_index:
        bounds_tmp = dom_layout.bounds[layout_node_index[index]]
        bs = [int(b / device_pixel_ratio) for b in bounds_tmp]
        bounds = bs[0], bs[1], bs[2], bs[3]
        if index == 0:
            root_bounds = bounds
        center = (
            int(bounds[0] + bounds[2] / 2),
            int(bounds[1] + bounds[3] / 2),
        )
    if index in dom_node_data.isClickable.index:
        is_clickable = True
    if index in input_value_node_index:
        v = dom_node_data.inputValue.value[input_value_node_index[index]]
        input_value = dom_strings[v] if v >= 0 else ""
    if index in dom_node_data.optionSelected.index:
        option_selected = True
    if index in dom_node_data.inputChecked.index:
        input_checked = True

    node = DOMNode(
        index=index,
        parent_node=parent_node,
        node_type=node_type,
        node_name=node_name,
        node_value=node_value,
        attributes=attributes,
        identifying_attributes=identifying_attributes,
        bounds=bounds,
        center=center,
        input_value=input_value,
        input_checked=input_checked,
        is_clickable=is_clickable,
        option_selected=option_selected,
        children=[],
        llm_id=None,
        node_ref=NodeRef(
            id=attributes.get("id"),
            href=attributes.get("href"),
            class_name=attributes.get("class"),
            type=attributes.get("type"),
            bounds=bounds,
            center=center,
            onclick=attributes.get("onclick"),
        ),
    )
    if parent_node:
        parent_node.children.append(node)
    nodes.append(node)

    child_indices = [
        i
        for i, parent in enumerate(dom_node_data.parentIndex)
        if parent == index
    ]
    for child_index in child_indices:
        child_nodes, _ = _create_dom_nodes(
            dom_node_data,
            dom_layout,
            dom_strings,
            layout_node_index,
            input_value_node_index,
            device_pixel_ratio,
            parent_node=node,
            index=child_index,
            root_bounds=root_bounds,
        )
        nodes.extend(child_nodes)

    if os.getenv("TEST_CHAOS_REMOVE_BOUNDS") == "1":
        node.bounds = None
        node.center = None
    return nodes, node


def create_all_dom_nodes(
    dom: ChromeDOM, width: float
) -> tuple[list[DOMNode], dict[int, DOMNode], dict[int, DOMNode], int]:
    """Create all DOM nodes.

    Args:
        dom: DOM of the page.
        width: The width of the page (generally obtained through Playwright's
            Page object).

    ```python
    import logging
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
    device_pixel_ratio = get_device_pixel_ratio(width, dom_layout)
    layout_node_index = _flip_layout_node_index(dom_layout)
    input_value_node_index = _flip_input_value_index(dom_nodes)
    nodes, root_node = _create_dom_nodes(
        dom_nodes,
        dom_layout,
        dom_strings,
        layout_node_index,
        input_value_node_index,
        device_pixel_ratio,
    )
    if root_node.bounds is None:
        err = "Root node bounds is None."
        raise ValueError(err)
    input_elements, clickable_elements, elements_count = (
        _get_interactive_elements(root_node, root_node.bounds)
    )
    return nodes, input_elements, clickable_elements, elements_count
