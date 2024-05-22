"""Crawling utilities for the browser module."""

import base64
import io
import json
import os
from io import BytesIO
from pathlib import Path

from PIL import Image
from playwright.sync_api._generated import (
    CDPSession,
)
from playwright.sync_api._generated import Page as PWPage

from conatus.utils.browser.chrome_types import (
    ChromeDOM,
    ChromeDOMDocument,
    ChromeDOMLayout,
    ChromeDOMNodeData,
    ChromeDOMStrings,
)
from conatus.utils.browser.elements import (
    CLICKABLE_ELEMENTS,
    INPUT_ELEMENTS,
)
from conatus.utils.browser.nodes import BoundsType, DOMNode, NodeRef


def screenshot_page(pw_page: PWPage) -> Image.Image:
    """Take a screenshot of the page.

    Args:
        pw_page (playwright.sync_api._generated.Page): Playwright page object.

    Returns:
        Image.Image: Screenshot of the page.

    """
    screenshot = pw_page.screenshot()
    return Image.open(io.BytesIO(screenshot)).convert("RGB")


def get_chrome_dom(client: CDPSession) -> ChromeDOM:
    """Get the Chrome DOM snapshot of the page.

    Args:
        client (playwright.sync_api._generated.CDPSession): CDPSession object.

    Returns:
        ChromeDOM: Chrome DOM of the page.
    """
    raw_dom = client.send(
        "DOMSnapshot.captureSnapshot",
        {
            "computedStyles": [],
            "includeDOMRects": True,
            "includePaintOrder": True,
        },
    )
    return ChromeDOM(
        documents=raw_dom["documents"],
        strings=raw_dom["strings"],
        raw_dom=raw_dom,
    )


def get_chrome_dom_from_json(path: Path) -> ChromeDOM:
    """Get the Chrome DOM snapshot of the page from a JSON file.

    Args:
        path (Path): Path to the JSON file.

    Returns:
        ChromeDOM: Chrome DOM of the page.
    """
    with Path.open(path) as f:
        raw_dom = json.load(f)
    return ChromeDOM(
        documents=raw_dom["documents"],
        strings=raw_dom["strings"],
        raw_dom=raw_dom,
    )


def get_page_title(dom: ChromeDOM) -> str:
    """Get the title of the page.

    Args:
        dom (conatus.utils.browser.chrome_types.ChromeDOM): DOM of the page.

    Returns:
        str: Title of the page.
    """
    return dom.strings[dom.documents[0].title]


def get_page_url(dom: ChromeDOM) -> str:
    """Get the URL of the page.

    Args:
        dom (conatus.utils.browser.chrome_types.ChromeDOM): DOM of the page.

    Returns:
        str: URL of the page.
    """
    return dom.strings[dom.documents[0].documentURL]


def get_base64_screenshot(img: Image.Image, img_res: int = 500) -> str:
    """Convert the screenshot to base64.

    Note the use of `img_res` to resize the image. We use it to reduce the
    size of the image. The equation is `img_res` x `img_res * H / W`. This
    means, for instance, that if the image is 1920 x 1080, and `img_res` is
    500, the image will be resized to 500 x 281.

    Args:
        img (PIL.Image.Image): Screenshot of the page.
        img_res (int): Resolution of the image. The image will be resized to
            `img_res` x `img_res * H / W`. Defaults to 500.

    Returns:
        str: Base64 encoded screenshot of the page.
    """
    width, height = img.size
    img = img.resize((img_res, int(img_res * height / width)))
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def get_dom_categories(
    dom: ChromeDOM,
) -> tuple[
    ChromeDOMStrings, ChromeDOMDocument, ChromeDOMLayout, ChromeDOMNodeData
]:
    """From a 'raw' Chrome snapshot, get the different categories of the DOM.

    Args:
        dom (conatus.utils.browser.chrome_types.ChromeDOM): DOM of the page.

    Returns:
        A tuple containing the following:
            - `dom_strings`: Strings in the DOM.
            - `document`: Document of the DOM.
            - `dom_layout`: Layout of the DOM.
            - `dom_nodes`: Nodes in the DOM.

    """
    dom_strings: ChromeDOMStrings = dom.strings
    document: ChromeDOMDocument = dom.documents[0]
    dom_layout: ChromeDOMLayout = document.layout
    dom_nodes: ChromeDOMNodeData = document.nodes
    return dom_strings, document, dom_layout, dom_nodes


def get_device_pixel_ratio(width: float, dom_layout: ChromeDOMLayout) -> float:
    """Get the device pixel ratio of the page.

    The device pixel ratio is the ratio between two types of pixels: CSS pixels
    and device pixels. Playwright knows the device pixels, and the Chrome DOM
    snapshot knows the CSS pixels. By reconciling the two, we can get the
    device pixel ratio.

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


def flip_layout_node_index(dom_layout: ChromeDOMLayout) -> dict[int, int]:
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


def flip_input_value_index(dom_nodes: ChromeDOMNodeData) -> dict[int, int]:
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


def create_dom_nodes(  # noqa: PLR0913, C901
    # DEVELOPER NOTES
    # TODO (lemeb): Maybe it makes sense to create a class for these arguments
    # and pass that instead. Not sure.
    # CTUS-7
    # We could split this function into smaller functions, but
    # I'm not sure if that would make it more readable.
    dom_nodes: ChromeDOMNodeData,
    dom_layout: ChromeDOMLayout,
    dom_strings: ChromeDOMStrings,
    layout_node_index: dict[int, int],
    input_value_node_index: dict[int, int],
    device_pixel_ratio: float,
    parent_node: DOMNode | None = None,
    index: int = 0,
    root_bounds: BoundsType = (0, 0, 0, 0),
) -> tuple[list[DOMNode], DOMNode]:
    """Create DOM nodes.

    Args:
        dom_nodes: Nodes in the DOM.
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

    node_type = dom_nodes.nodeType[index]
    node_name = dom_strings[dom_nodes.nodeName[index]].lower()
    node_value = (
        dom_strings[dom_nodes.nodeValue[index]].strip()
        if dom_nodes.nodeValue[index] >= 0
        else None
    )
    backend_node_id = dom_nodes.backendNodeId[index]
    attributes: dict[str, str] = {}
    attrs = dom_nodes.attributes[index]
    for att1, att2 in zip(attrs[::2], attrs[1::2], strict=False):
        attributes[dom_strings[att1]] = dom_strings[att2]
    readable_attributes = {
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
    if index in dom_nodes.isClickable.index:
        is_clickable = True
    if index in input_value_node_index:
        v = dom_nodes.inputValue.value[input_value_node_index[index]]
        input_value = dom_strings[v] if v >= 0 else ""
    if index in dom_nodes.optionSelected.index:
        option_selected = True
    if index in dom_nodes.inputChecked.index:
        input_checked = True

    node = DOMNode(
        index=index,
        parent_node=parent_node,
        parentId=parent_node.index if parent_node else None,
        nodeType=node_type,
        nodeName=node_name,
        nodeValue=node_value,
        backendNodeId=backend_node_id,
        attributes=attributes,
        readable_attributes=readable_attributes,
        bounds=bounds,
        center=center,
        inputValue=input_value,
        inputChecked=input_checked,
        isClickable=is_clickable,
        optionSelected=option_selected,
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
        i for i, parent in enumerate(dom_nodes.parentIndex) if parent == index
    ]
    for child_index in child_indices:
        child_nodes, _ = create_dom_nodes(
            dom_nodes,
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


def find_interactive_elements(
    node: DOMNode,
    root_bounds: BoundsType,
    clickable_elements: dict[int, DOMNode] | None = None,
    input_elements: dict[int, DOMNode] | None = None,
    count: int = 0,
) -> tuple[dict[int, DOMNode], dict[int, DOMNode], int]:
    """Find interactive elements in the DOM.

    Interactive elements are elements that can be clicked or inputted into.

    Args:
        node: DOM node.
        root_bounds: Bounds of the root node.
        clickable_elements: Clickable elements in the DOM. Essentially
            defaults to {}.
        input_elements: Input elements in the DOM. Essentially
            defaults to {}.
        count: Count of the elements. Defaults to 0.

    Returns:
        A tuple containing the following:
            - `input_elements`: Input elements in the DOM.
            - `clickable_elements`: Clickable elements in the DOM.
            - `count`: Count of the elements.
    """
    if clickable_elements is None:
        clickable_elements = {}
    if input_elements is None:
        input_elements = {}
    # TODO (lemeb): Move the detection of elements to what the ChromeDOM
    # snapshot actually says.
    # CTUS-5
    clickable = (
        node.nodeName in CLICKABLE_ELEMENTS
        and node.isClickable
        and node.center is not None
    ) or (node.nodeName == "input" and node.isClickable)

    inputable = node.nodeName in INPUT_ELEMENTS or node.inputValue is not None

    visible = node.on_screen(
        root_bounds
    ) and "visibility: hidden" not in node.attributes.get("style", "")

    if visible and (clickable or inputable):
        # TODO (lemeb): Small gap in coverage: could we actually get inputable
        # elements that are not actually clickable?
        # CTUS-6
        if clickable:  # pragma: no branch
            clickable_elements[count] = node
        if inputable:
            input_elements[count] = node
        node.llm_id = count
        count += 1

    for child in node.children:
        input_elements, clickable_elements, count = find_interactive_elements(
            child, root_bounds, clickable_elements, input_elements, count
        )

    return input_elements, clickable_elements, count


def create_all_dom_nodes(
    dom: ChromeDOM, width: float
) -> tuple[list[DOMNode], dict[int, DOMNode], dict[int, DOMNode], int]:
    """Create all DOM nodes.

    Args:
        dom: DOM of the page.
        width: The width of the page (generally obtained through Playwright's
            Page object).

    Returns:
        A tuple containing the following:
            - `nodes`: List of DOM nodes.
            - `input_elements`: Input elements in the DOM.
            - `clickable_elements`: Clickable elements in the DOM.
            - `elements_count`: Count of the elements.

    Raises:
        ValueError: If the root node bounds is None.
    """
    dom_strings, _, dom_layout, dom_nodes = get_dom_categories(dom)
    device_pixel_ratio = get_device_pixel_ratio(width, dom_layout)
    layout_node_index = flip_layout_node_index(dom_layout)
    input_value_node_index = flip_input_value_index(dom_nodes)
    nodes, root_node = create_dom_nodes(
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
        find_interactive_elements(root_node, root_node.bounds)
    )
    return nodes, input_elements, clickable_elements, elements_count
