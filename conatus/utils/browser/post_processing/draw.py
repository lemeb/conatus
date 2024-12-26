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
from conatus.utils.browser import Browser
from conatus.utils.browser.post_processing import screenshot
from conatus.utils.browser.post_processing import draw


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

import asyncio
import json
import logging
from pathlib import Path

from playwright.async_api._generated import Page as PWPage

from conatus.utils.browser.dom.nodes import DOMNode
from conatus.utils.browser.page import Page
from conatus.utils.run_async import run_async

logger = logging.getLogger("conatus")


NodeInputClick = list[tuple[DOMNode, bool, bool]]
"""Type for input and clickable nodes."""


def _bbox_to_dict(
    bb: tuple[float | int, float | int, float | int, float | int],
) -> dict[str, int]:
    """Convert a bounding box to a dictionary to pass to `mark_page.js`.

    Essentially converts:

    `[808, 11, 102, 15]` to

    `{"left": 808, "top": 11, "width": 102, "height": 15}`

    Args:
        bb: The bounding box.

    Returns:
        The bounding box as a dictionary.
    """
    return {
        "left": int(bb[0]),
        "top": int(bb[1]),
        "width": int(bb[2]),
        "height": int(bb[3]),
    }


async def _load_mark_page_script(pw_page: PWPage) -> None:
    """Loads the script on Playwright page."""
    # Load and run the script
    with Path.open(Path(__file__).parent / "mark_page.js") as f:
        mark_page_script = f.read()
    await pw_page.evaluate(mark_page_script)


async def draw_boxes_async(page: Page, *, chaos: bool = False) -> None:
    """Draw the boxes on the page.

    The drawing is performed in the background. When a new page is loaded,
    the boxes will disappear.

    Args:
        page: The page to draw on.
        chaos: Whether to artificially crash the drawing. Here for
            testing. Defaults to False.

    Raises:
        ValueError: If we detect an error in the bounding boxes list (e.g.
            the bounding boxes list is None or its length is not 4)
        TimeoutError: If the draws couldn't be drawn in time.
    """
    all_nodes = _get_input_click_nodes(
        page.last_step.input_elements, page.last_step.clickable_elements
    )
    # Bounding boxes: left, top, width, height
    b_boxes_list = [node[0].bounds for node in all_nodes]

    b_boxes: list[tuple[dict[str, list[dict[str, int]]], int]] = []
    for i, item in enumerate(b_boxes_list):
        if item is None or len(item) != 4:  # noqa: PLR2004 # pragma: no cover
            # This is is dependent on the Playwright page being initialized
            # correctly, and therefore is hard to test.
            msg = f"We have a problem with our b_boxes list:{b_boxes_list}"
            logger.error(msg)
            raise ValueError(msg)
        rect_object = {"rects": [_bbox_to_dict(item)]}
        b_boxes.append((rect_object, i))

    await _load_mark_page_script(page.pw_page)
    attempts = 2 if chaos else 10
    j = 0
    for i in range(attempts):  # pragma: no branch
        # Normally, we should break before the 10th iteration
        j = i
        try:
            if chaos:
                await page.pw_page.evaluate("chaos()")
            await page.pw_page.evaluate("unmarkPage()")
            await page.pw_page.evaluate(f"boundBoxIter({json.dumps(b_boxes)})")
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


def draw_boxes(page: Page, *, chaos: bool = False) -> None:
    """Draw the boxes on the page.

    More information can be found in the docstring of [`draw_boxes_async`](
    #conatus.utils.browser.post_processing.draw.draw_boxes_async), the async
    sibling of this function.

    Args:
        page: The page to draw on.
        chaos: Whether to artificially crash the drawing. Here for
            testing. Defaults to False.
    """
    run_async(draw_boxes_async(page, chaos=chaos), loop=page.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]


async def undraw_boxes_async(page: Page) -> None:
    """Undraw any boxes that have been drawn on the page.

    Args:
        page: The page to draw on.
    """
    await _load_mark_page_script(page.pw_page)
    await page.pw_page.evaluate("unmarkPage()")


def undraw_boxes(page: Page) -> None:
    """Undraw any boxes that have been drawn on the page.

    More information can be found in the docstring of [`undraw_boxes_async`](
    #conatus.utils.browser.post_processing.draw.undraw_boxes_async), the async
    sibling of this function.

    Args:
        page: The page to draw on.
    """
    run_async(undraw_boxes_async(page), loop=page.pw_page._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]


# TODO(lemeb): Move this method away from post_processing.draw to make it
# more user-friendly
# Ideally we put it within `Step`
# CTUS-32


def _get_input_click_nodes(
    inputs: dict[int, DOMNode], clickables: dict[int, DOMNode]
) -> NodeInputClick:
    """Convert input and clickable nodes to a list that is easier to process.

    Args:
        inputs: The input nodes.
        clickables: The clickable nodes.

    Returns:
        NodeInputClick: A tuple of the form `(node, is_input, is_clickable)`.
    """
    all_nodes: NodeInputClick = []
    for k in inputs.keys() | clickables.keys():
        # Testing the presence of the key in both dictionaries
        node_inp, node_click = inputs.get(k), clickables.get(k)
        # Handling the case where a node is both inputable and clickable
        if node_inp and node_click:
            all_nodes.append((node_inp, True, True))
        # TODO(lemeb): Find a URL where there are nodes that are inputs
        # but are not clickable (is this a thing?)
        # CTUS-14
        elif node_inp:  # pragma: no cover
            all_nodes.append((node_inp, True, False))
        elif node_click:  # pragma: no branch
            all_nodes.append((node_click, False, True))
    return all_nodes


# TODO(lemeb): What is this doing here?
# CTUS-30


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
