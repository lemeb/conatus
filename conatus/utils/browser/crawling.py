"""Crawling utilities for the browser module."""

import base64
import io
from io import BytesIO

from PIL import Image
from playwright.sync_api._generated import (
    CDPSession,
)
from playwright.sync_api._generated import Page as PWPage

from conatus.utils.browser.chrome_types import (
    BoundsListType,
    BoundsType,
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
from conatus.utils.browser.nodes import DOMNode, NodeRef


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
    return ChromeDOM(**raw_dom)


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


def parse_dom_nodes(
    dom: ChromeDOM,
) -> tuple[
    ChromeDOMStrings,
    ChromeDOMDocument,
    ChromeDOMLayout,
    ChromeDOMNodeData,
    BoundsListType,
]:
    """Parse a variety of DOM data from a 'raw' Chrome snapshot.

    Args:
        dom (conatus.utils.browser.chrome_types.ChromeDOM): DOM of the page.

    Returns:
        A tuple containing the following:
            - `dom_strings`: Strings in the DOM.
            - `document`: Document of the DOM.
            - `dom_layout`: Layout of the DOM.
            - `dom_nodes`: Nodes in the DOM.
            - `screen_bounds`: Bounds of the screen.

    """
    dom_strings: ChromeDOMStrings = dom.strings
    document: ChromeDOMDocument = dom.documents[0]
    dom_layout: ChromeDOMLayout = document.layout
    dom_nodes: ChromeDOMNodeData = document.nodes
    screen_bounds: BoundsListType = dom_layout.bounds
    return dom_strings, document, dom_layout, dom_nodes, screen_bounds


def get_device_pixel_ratio(
    pw_page: PWPage, dom_layout: ChromeDOMLayout
) -> float:
    """Get the device pixel ratio of the page.

    Args:
        pw_page: Playwright page object.
        dom_layout: Layout of the DOM.

    Returns:
        float: Device pixel ratio of the page.

    Raises:
        TypeError: If the height of the screen bounds is not an integer.
    """
    screen_bounds = dom_layout.bounds[0]
    width: int = int(pw_page.evaluate("window.screen.width"))
    if not isinstance(screen_bounds[2], int):
        err = "Height of screen bounds is not an integer."
        raise TypeError(err)
    return screen_bounds[2] / width


def create_node_index_flipped(dom_layout: ChromeDOMLayout) -> dict[int, int]:
    """Create a flipped index of the node index.

    This makes it easier to traverse the DOM.

    Args:
        dom_layout: Layout of the DOM.

    Returns:
        dict[int, int]: Flipped index of the node index.
    """
    return {v: k for k, v in enumerate(dom_layout.nodeIndex)}


def create_input_value_flipped(dom_nodes: ChromeDOMNodeData) -> dict[int, int]:
    """Create a flipped index of the input value.

    This makes it easier to traverse the DOM.

    Args:
        dom_nodes: Nodes in the DOM.

    Returns:
        dict[int, int]: Flipped index of the input value.
    """
    return {v: k for k, v in enumerate(dom_nodes.inputValue.index)}


def create_dom_nodes(  # noqa: PLR0913
    # Maybe it makes sense to create a class for these arguments
    # and pass that instead. Not sure.
    dom_nodes: ChromeDOMNodeData,
    dom_layout: ChromeDOMLayout,
    dom_strings: ChromeDOMStrings,
    node_index_flipped: dict[int, int],
    input_value_flipped: dict[int, int],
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
        node_index_flipped: Flipped index of the node index.
        input_value_flipped: Flipped index of the input value.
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

    node_type = dom_strings[dom_nodes.nodeType[index]]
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
        # cut off long URLs
        attributes[dom_strings[att1]] = dom_strings[att2][:100]
    readable_attributes = {
        k: v
        for k, v in attributes.items()
        if k in ["id", "class", "name", "type", "value"]
    }
    if index in node_index_flipped:
        # This `if` might be redundant, but I'm not sure.
        bounds_tmp = dom_layout.bounds[node_index_flipped[index]]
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
    if index in input_value_flipped:
        v = dom_nodes.inputValue.value[input_value_flipped[index]]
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
            node_index_flipped,
            input_value_flipped,
            device_pixel_ratio,
            parent_node=node,
            index=child_index,
            root_bounds=root_bounds,
        )
        nodes.extend(child_nodes)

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
        if clickable:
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
    dom: ChromeDOM, pw_page: PWPage
) -> tuple[list[DOMNode], dict[int, DOMNode], dict[int, DOMNode], int]:
    """Create all DOM nodes.

    Args:
        dom: DOM of the page.
        pw_page: Playwright page object.

    Returns:
        A tuple containing the following:
            - `nodes`: List of DOM nodes.
            - `input_elements`: Input elements in the DOM.
            - `clickable_elements`: Clickable elements in the DOM.
            - `elements_count`: Count of the elements.

    Raises:
        ValueError: If the root node bounds is None.
    """
    dom_strings, document, dom_layout, dom_nodes, screen_bounds = (
        parse_dom_nodes(dom)
    )
    device_pixel_ratio = get_device_pixel_ratio(pw_page, dom_layout)
    node_index_flipped = create_node_index_flipped(dom_layout)
    input_value_flipped = create_input_value_flipped(dom_nodes)
    nodes, root_node = create_dom_nodes(
        dom_nodes,
        dom_layout,
        dom_strings,
        node_index_flipped,
        input_value_flipped,
        device_pixel_ratio,
    )
    if root_node.bounds is None:
        err = "Root node bounds is None."
        raise ValueError(err)
    input_elements, clickable_elements, elements_count = (
        find_interactive_elements(root_node, root_node.bounds)
    )
    return nodes, input_elements, clickable_elements, elements_count
