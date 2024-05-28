"""A few classes that are representations for underlying HTML nodes.

The three classes are :

* [**`DOMNode`**](nodes.md#conatus.utils.browser.dom_types.nodes.DOMNode): The
  main class that represents a node in the DOM. It is largely
  derived from [`ChromeDOMNodeData`](
  chrome.md#conatus.utils.browser.dom_types.chrome.ChromeDOMNodeData),
  but is cleaner and is packaged as a tree structure. It is the last step in
  the processing of the DOM.

  * [**`NodeRef`**](nodes.md#conatus.utils.browser.dom_types.nodes.NodeRef): A
  class that is used to disambiguate between different nodes in
  the HTML. It is meant to be read from, and written to, YAML files.


* `NodeTypeEnum`: An enum that represents the `nodeType` attribute of a DOM
  node. It's a little nerdy, but can be useful when traversing the DOM.

More information:

* [**API: Raw Chrome DOM classes**](chrome.md)

"""

from enum import IntEnum
from typing import Optional

from pydantic import BaseModel

from conatus.utils.browser.dom_types.html_elements import VOID_ELEMENTS

BoundsType = tuple[int | float, int | float, int | float, int | float]
""" Bounds of a node, represented as a tuple of 4 integers or floats. """


class NodeTypeEnum(IntEnum):
    """`nodeType` enum.

    This is a representation of the `nodeType` attribute of a DOM node.
    `nodeType` can be something like an Element, an Attribute, a Text node,
    a Document node, etc. Not all nodes are created equal.

    More information on `nodeType` can be found on the
    [MDN Web Docs](https://developer.mozilla.org/en-US/docs/Web/API/Node/nodeType).
    """

    ELEMENT: int = 1
    ATTRIBUTE: int = 2
    TEXT: int = 3
    CDATA_SECTION: int = 4
    ENTITY_REFERENCE: int = 5
    ENTITY_NODE: int = 6
    PROCESSING_INSTRUCTION: int = 7
    COMMENT: int = 8
    DOCUMENT: int = 9
    DOCUMENT_TYPE: int = 10
    DOCUMENT_FRAGMENT: int = 11
    NOTATION: int = 12


class NodeRef(BaseModel):
    """Edited representation of a node in the HTML.

    `NodeRef` is a workhorse that is used to disambiguate between
    different nodes in the HTML. If needed, we write it as YAML in the
    recipe folders.

    Attributes:
        id: The `id` attribute of the node in the HTML.
        href: The `href` attribute of the node in the HTML.
        class_name: The `class` attribute of the node in the HTML.
        type: The type of the node.
        bounds: The bounds of the node.
        center: The center of the node.
        onclick: The `onclick` attribute of the node in the HTML.
    """

    id: str | None
    href: str | None
    class_name: str | None
    type: str | None
    bounds: BoundsType | None
    center: tuple[int, int] | None
    onclick: str | None


class DOMNode(BaseModel):
    """Node in the DOM.

    This class is a workhorse for HTML processing. It is meant to be the primary
    interface for developers. It is a tree structure that is derived from
    [`ChromeDOMNodeData`](
    chrome.md#conatus.utils.browser.dom_types.chrome.ChromeDOMNodeData) and its
    associated classes.

    ![How the DOM is processed](../../NarrativeSlides/NarrativeSlides.034.jpeg)

    ```python
    from conatus.utils.browser import Browser

    url = "https://example.com"
    browser = Browser()
    browser.goto(url)
    ```

    Attributes: Attributes specific to `DOMNode`:
        index: Index of the node in the DOM.
        parent_node: Parent node of the current node.
        children: Children of the node.
        readable_attributes: Readable attributes of the node.
        bounds: Bounds of the node.
        center: Center of the node.
        llm_id: ID of the node in the LLM.
        node_ref: The `NodeRef` representation of the node.

    Attributes: Attributes inherited from `ChromeDOMNodeData`:
        node_type: `nodeType` of the node.
            _See [`NodeTypeEnum`](nodes.md#conatus.utils.browser.dom_types.nodes.NodeTypeEnum)._
        node_name: `nodeName` of the node.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus.utils.browser.dom_types.chrome.ChromeDOMNodeData)_.
        node_value: `nodeValue` of the node.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus.utils.browser.dom_types.chrome.ChromeDOMNodeData)_.
        attributes: Attributes of an Element node.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus.utils.browser.dom_types.chrome.ChromeDOMNodeData)_.
        input_value: Input value of the node (if input node).
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus.utils.browser.dom_types.chrome.ChromeDOMNodeData)_.
        input_checked: Whether the input is checked.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus.utils.browser.dom_types.chrome.ChromeDOMNodeData)_.
        is_clickable: Whether the node is clickable.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus.utils.browser.dom_types.chrome.ChromeDOMNodeData)_.
        option_selected: Whether the option is selected.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus.utils.browser.dom_types.chrome.ChromeDOMNodeData)_.
    """  # noqa: E501

    index: int

    # Parent node
    parent_node: Optional["DOMNode"]

    # Standard DOM node properties
    node_type: NodeTypeEnum
    node_name: str
    node_value: str | None
    attributes: dict[str, str]
    readable_attributes: dict[str, str]
    bounds: BoundsType | None
    center: tuple[int, int] | None
    input_value: str | None
    input_checked: bool
    is_clickable: bool
    option_selected: bool
    children: list["DOMNode"]
    llm_id: int | None
    node_ref: NodeRef

    # TODO (lemeb): Add tag_type and potential other interesting things
    # to the DOMNode for easier processing
    # CTUS-21

    # TODO (lemeb): Change the representation to something more
    # developer-friendly
    # CTUS-20
    def __repr__(self, indent: int = 0) -> str:
        """Return a string representation of the node.

        Taken from Globot, this was mostly used to send a version
        of the HTML to LLMs. We use it to print the HTML.

        Args:
            indent: The indentation level.

        Returns:
            str: The string representation of the node.
        """
        if self.node_name == "#text":
            return " " * indent + (self.node_value or "")

        attr_str = " ".join(
            [f'{k}="{v}"' for k, v in self.readable_attributes.items()]
        )
        attr_str = " " + attr_str if attr_str else ""
        open_tag = f"<{self.node_name}{attr_str}>"
        close_tag = f"</{self.node_name}>"

        if len(self.children) == 0:
            return (" " * indent + open_tag) + (
                close_tag if self.node_name not in VOID_ELEMENTS else ""
            )

        # special case for elements with only one text child -> one-line element
        if len(self.children) == 1 and self.children[0].node_name == "#text":
            return (
                (" " * indent + open_tag)
                + self.children[0].__repr__()
                + close_tag
            )

        children_repr = "\n".join(
            [child.__repr__(indent + 2) for child in self.children]
        )
        return (
            (" " * indent + open_tag)
            + "\n"
            + children_repr
            + "\n"
            + (" " * indent + close_tag)
        )

    def on_screen(self, screen_bounds: BoundsType) -> bool:
        """Check if the node is on screen.

        Args:
            screen_bounds: Bounds of the screen.

        Returns:
            bool: Whether the node is on screen.
        """
        four_bounds = 4
        if len(self.children) > 0:
            return any(
                child.on_screen(screen_bounds) for child in self.children
            )

        if (
            self.bounds is None
            or len(self.bounds) != four_bounds
            or self.bounds[2] * self.bounds[3] == 0
        ):
            return False

        x, y, w, h = self.bounds
        win_upper_bound, win_left_bound, win_width, win_height = screen_bounds
        win_right_bound = win_left_bound + win_width
        win_lower_bound = win_upper_bound + win_height
        return (
            x < win_right_bound
            and x + w > win_left_bound
            and y < win_lower_bound
            and y + h > win_upper_bound
        )

    def inner_text(self) -> str:
        """Get the inner text of the node.

        Returns:
            str: The inner text of the node.
        """
        if self.node_name == "#text":
            return self.node_value or ""

        return "".join([child.inner_text() for child in self.children])
