"""Utilities to draw nodes on a webpage.

Inspired by WebVoyager...
"""

# TODO (lemeb): Finish documentation
# CTUS-12

import json
import logging
import time
from pathlib import Path

from conatus.utils.browser.dom_types.nodes import DOMNode
from conatus.utils.browser.page import Page

logger = logging.getLogger("conatus")


NodeInputClick = list[tuple[DOMNode, bool, bool]]
"""Type for input and clickable nodes."""


def _bbox_to_dict(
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
        TimeoutError: If the nodes cannot be drawn on the page after
            10 attempts
    """
    return {
        "left": int(bb[0]),
        "top": int(bb[1]),
        "width": int(bb[2]),
        "height": int(bb[3]),
    }


def draw_nodes(
    page: Page, all_nodes: NodeInputClick, *, chaos: bool = False
) -> None:
    """Draws the nodes on the page.

    Args:
        page: The page to draw on.
        all_nodes: The nodes to draw, in the format of
            `[(node, is_input, is_clickable), ...]`.
        chaos: Whether to artificially crash the drawing. Here for
            testing. Defaults to False.

    Returns:
        None
    """
    # left, top, width, height
    bboxes_list = [node[0].bounds for node in all_nodes]

    bboxes: list[tuple[dict[str, list[dict[str, int]]], int]] = []
    for i, item in enumerate(bboxes_list):
        if item is None or len(item) != 4:  # noqa: PLR2004 # pragma: no cover
            # This is is dependent on the Playwright page being initialized
            # correctly, and therefore is hard to test.
            msg = f"We have a problem with our bboxes list:{bboxes_list}"
            logger.error(msg)
            raise ValueError(msg)
        rect_object = {"rects": [_bbox_to_dict(item)]}
        bboxes.append((rect_object, i))
    # Get this file folder
    folder = Path(__file__).parent
    with Path.open(Path(f"{folder}/mark_page.js")) as f:
        mark_page_script = f.read()
    page.pw_page.evaluate(mark_page_script)
    attempts = 2 if chaos else 10
    j = 0
    for i in range(attempts):  # pragma: no branch
        # Normally, we should break before the 10th iteration
        j = i
        try:
            if chaos:
                page.pw_page.evaluate("chaos()")
            page.pw_page.evaluate("unmarkPage()")
            page.pw_page.evaluate(f"boundBoxIter({json.dumps(bboxes)})")
            break
        except Exception as e:  # noqa: BLE001
            # May be loading...
            logger.debug(f"{e}, no big deal, we'll wait 3 more seconds")
            # sleep for 3 seconds
            time.sleep(3)
    if j >= attempts - 1:
        msg = "We couldn't draw the nodes on the page."
        logger.error(msg)
        raise TimeoutError(msg)


def get_input_click_nodes(
    inputs: dict[int, DOMNode], clickables: dict[int, DOMNode]
) -> NodeInputClick:
    """Get the input and clickable nodes from a page.

    Args:
        inputs: The input nodes.
        clickables: The clickable nodes.

    Returns:
        NodeInputClick: The input and clickable nodes.
    """
    all_nodes: NodeInputClick = []
    for k in inputs.keys() | clickables.keys():
        # Testing the presence of the key in both dictionaries
        node_inp, node_click = inputs.get(k), clickables.get(k)
        # Handling the case where a node is both inputable and clickable
        if node_inp and node_click:
            all_nodes.append((node_inp, True, True))
        # TODO (lemeb): Find a URL where there are nodes that are inputs
        # but are not clickable (is this a thing?)
        # CTUS-14
        elif node_inp:  # pragma: no cover
            all_nodes.append((node_inp, True, False))
        elif node_click:  # pragma: no branch
            all_nodes.append((node_click, False, True))
    return all_nodes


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
        s += f"- Attributes: {node.identifying_attributes}\n"
        s += f"- HTML: {node!r}\n"
        s += "------\n"
    return s
