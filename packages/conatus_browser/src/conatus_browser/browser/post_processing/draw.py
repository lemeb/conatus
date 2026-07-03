"""🎨 Utilities to draw boxes on a webpage.

**Annotated screenshots help the LLM think**. We have observed that an optimal
approach to get LLMs to navigate the web efficiently is to give them annotated
screenshots. These screenshots feature a box, with a number, around every part
of the page that the LLM can act upon: input elements and clickable elements.

* In practice, such screenshots will look like this:
  ![How the DOM is processed](../../img/screenshot_annotated.png)

**This module only draws boxes**. You probably will want to use the
[screenshot utilities](screenshot.md) to retrieve an image of the webpage
with these boxes.

```python
from conatus_browser.browser import Browser
from conatus_browser.browser.post_processing import screenshot
from conatus_browser.browser.post_processing import draw


url = "https://inputtypes.com"
browser = Browser()
browser.goto(url)
page = browser.page
ss = page.last_screenshot
ss.save("tests/tmp/ss_no_boxes.png")
# Check it out screenshot doesn't feature any boxes

draw.draw_boxes(page)
ss, ss_b64 = screenshot.get_screenshots(page)
ss.save("tests/tmp/ss_boxes.png")
# Now ss features boxes
```

## Additional references

* [**WebVoyager**](https://github.com/MinorJerry/WebVoyager), a heavy
  inspiration for this module.
* [**API: Screenshot utilities**](screenshot.md): to retrieve images of
  the webpage with the boxes drawn.
"""
# pyright: reportImportCycles=false

import asyncio
import json
import sys
from pathlib import Path
from typing import TYPE_CHECKING, cast, overload

from conatus_common.logger import logger
from conatus_common.run_async import run_async
from playwright.async_api import Page as PWPage

from conatus_browser.browser.dom.nodes import BoundsType, DOMNode

if TYPE_CHECKING:  # pragma: no cover
    from conatus_browser.browser.page import Page
    from conatus_browser.browser.step import Step

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (
        TypedDict,  # pyright: ignore[reportUnreachable]
    )


class NodeInputClick(TypedDict):
    """Type for input and clickable nodes."""

    node: DOMNode
    is_input: bool
    is_clickable: bool


class BBoxDict(TypedDict):
    """Type for a bounding box."""

    left: int
    top: int
    width: int
    height: int


def _bbox_to_dict(bounding_box: BoundsType) -> BBoxDict:
    """Convert a bounding box to a dictionary to pass to `mark_page.js`.

    Essentially converts:

    `[808, 11, 102, 15]` to

    `{"left": 808, "top": 11, "width": 102, "height": 15}`

    Args:
        bounding_box: The bounding box.

    Returns:
        The bounding box as a dictionary.
    """
    return {
        "left": int(bounding_box[0]),
        "top": int(bounding_box[1]),
        "width": int(bounding_box[2]),
        "height": int(bounding_box[3]),
    }


async def _load_mark_page_script(pw_page: PWPage) -> None:
    """Loads the script on Playwright page."""
    # Load and run the script
    with Path.open(Path(__file__).parent / "mark_page.js") as f:
        mark_page_script = f.read()
    await pw_page.evaluate(mark_page_script)


@overload
async def draw_boxes_async(
    page: "Page", *, step: None = None, chaos: bool = False
) -> None: ...


@overload
async def draw_boxes_async(
    page: None = None, *, step: "Step", chaos: bool = False
) -> None: ...


async def draw_boxes_async(
    page: "Page | None" = None,
    *,
    step: "Step | None" = None,
    chaos: bool = False,
) -> None:
    """Draw the boxes on the page.

    The drawing is performed in the background. When a new page is loaded,
    the boxes will disappear.

    Args:
        page: The page to draw on.
        step: The step to draw on. Note that `page` and `step` are mutually
            exclusive.
        chaos: Whether to artificially crash the drawing. Here for
            testing. Defaults to False.

    Raises:
        ValueError: If we detect an error in the bounding boxes list (e.g.
            the bounding boxes list is None or its length is not 4)
    """
    match page, step:
        case None, None:
            msg = "Either `page` or `step` must be provided."
            raise ValueError(msg)
        case None, _:
            step = cast("Step", step)  # pyright: ignore[reportUnnecessaryCast]
            all_nodes = get_input_click_nodes(
                step.input_elements, step.clickable_elements
            )
            pw_page = step.pw_page
            step.input_click_nodes = all_nodes
        case _, None:
            page = cast("Page", page)  # pyright: ignore[reportUnnecessaryCast]
            all_nodes = get_input_click_nodes(
                page.last_step.input_elements, page.last_step.clickable_elements
            )
            pw_page = page.pw_page
        case _, _:  # pragma: no branch
            msg = "Either `page` or `step` must be provided, not both."
            raise ValueError(msg)

    bounds_and_index_list = [
        (index, node["node"].bounds) for index, node in all_nodes.items()
    ]

    b_boxes: dict[int, BBoxDict] = {}
    for index, bounds in bounds_and_index_list:
        if bounds is None:  # pragma: no cover
            # This is is dependent on the Playwright page being initialized
            # correctly, and therefore is hard to test.
            msg = (
                f"We have a problem with our b_boxes list:"
                f" {bounds_and_index_list}"
            )
            logger.error(msg)
            raise ValueError(msg)
        rect_object = _bbox_to_dict(bounds)
        b_boxes[index] = rect_object

    await _load_mark_page_script(pw_page)
    await _attempt_draw_boxes(pw_page, b_boxes, chaos=chaos)


async def _attempt_draw_boxes(
    pw_page: PWPage, b_boxes: dict[int, BBoxDict], *, chaos: bool = False
) -> None:
    """Attempt to draw the boxes on the page.

    Args:
        pw_page: The Playwright page.
        b_boxes: The bounding boxes to draw.
        chaos: Whether to artificially crash the drawing. Here for
            testing. Defaults to False.

    Raises:
        TimeoutError: If the draws couldn't be drawn in time.
    """
    attempts = 2 if chaos else 10
    j = 0
    for i in range(attempts):  # pragma: no branch
        # Normally, we should break before the 10th iteration
        j = i
        try:
            if chaos:
                await pw_page.evaluate("chaos()")
            await pw_page.evaluate("unmarkPage()")
            await pw_page.evaluate(f"boundBoxIter({json.dumps(b_boxes)})")
            break
        except Exception as e:  # noqa: BLE001
            # May be loading...
            logger.debug(f"{e}, no big deal, we'll wait 3 more seconds")
            # sleep for 3 seconds
            await asyncio.sleep(3)
    if j >= attempts - 1:
        msg = "We couldn't draw the nodes on the page."
        logger.error(msg)
        raise TimeoutError(msg)


def draw_boxes(page: "Page", *, chaos: bool = False) -> None:
    """Draw the boxes on the page.

    More information can be found in the docstring of [`draw_boxes_async`](
    #conatus_browser.browser.post_processing.draw.draw_boxes_async), the async
    sibling of this function.

    Args:
        page: The page to draw on.
        chaos: Whether to artificially crash the drawing. Here for
            testing. Defaults to False.
    """
    run_async(draw_boxes_async(page, chaos=chaos), loop=page.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]


async def undraw_boxes_async(page: "Page") -> None:
    """Undraw any boxes that have been drawn on the page.

    Args:
        page: The page to draw on.
    """
    await _load_mark_page_script(page.pw_page)
    await page.pw_page.evaluate("unmarkPage()")


def undraw_boxes(page: "Page") -> None:
    """Undraw any boxes that have been drawn on the page.

    More information can be found in the docstring of [`undraw_boxes_async`](
    #conatus_browser.browser.post_processing.draw.undraw_boxes_async), the async
    sibling of this function.

    Args:
        page: The page to draw on.
    """
    run_async(undraw_boxes_async(page), loop=page.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]


# TODO(lemeb): Move this method away from post_processing.draw to make it
# more user-friendly
# Ideally we put it within `Step`
# CTUS-32


def get_input_click_nodes(
    inputs: dict[int, DOMNode], clickables: dict[int, DOMNode]
) -> dict[int, NodeInputClick]:
    """Convert input and clickable nodes to a list that is easier to process.

    Args:
        inputs: The input nodes.
        clickables: The clickable nodes.

    Returns:
        NodeInputClick: A tuple of the form `(node, is_input, is_clickable)`.
    """
    all_nodes: dict[int, NodeInputClick] = {}
    for i, k in enumerate(inputs.keys() | clickables.keys()):
        # Testing the presence of the key in both dictionaries
        node_inp, node_click = inputs.get(k), clickables.get(k)
        # Handling the case where a node is both inputable and clickable
        if node_inp and node_click:
            all_nodes[i] = {
                "node": node_inp,
                "is_input": True,
                "is_clickable": True,
            }
        # TODO(lemeb): Find a URL where there are nodes that are inputs
        # but are not clickable (is this a thing?)
        # CTUS-14
        elif node_inp:  # pragma: no cover
            all_nodes[i] = {
                "node": node_inp,
                "is_input": True,
                "is_clickable": False,
            }
        elif node_click:  # pragma: no branch
            all_nodes[i] = {
                "node": node_click,
                "is_input": False,
                "is_clickable": True,
            }
    return all_nodes


# TODO(lemeb): What is this doing here?
# CTUS-30


def html_description_for_llm(all_nodes: dict[int, NodeInputClick]) -> str:
    """Returns a string representation of the nodes optimized for LLMs.

    Alternative to the approach in Globot. See `DOMNode.__repr__` for
    more information.

    Args:
        all_nodes (dict[int, NodeInputClick]): The nodes to describe.

    Returns:
        str: The string representation of the nodes.
    """
    s = ""
    for i, node in all_nodes.items():
        attrs_exc = {"_uid", "uid", "node_name"}
        identifying_attributes = node["node"].identifying_attributes
        attrs_json = identifying_attributes.model_dump_json(exclude=attrs_exc)
        s += (
            f"<node id={i} clickable={node['is_clickable']}"
            f" inputable={node['is_input']}>\n"
            f"- ID: {node['node'].attributes.get('id', 'N/A')}\n"
            f"- On Click: {node['node'].attributes.get('onclick', 'N/A')}\n"
            f"- Attributes: {attrs_json}\n"
            f"- HTML: {node['node']!r}\n"
            "------\n"
        )
    return s
