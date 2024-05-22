"""Different node classes."""

from enum import IntEnum
from typing import Optional

from pydantic import BaseModel

from conatus.utils.browser.elements import VOID_ELEMENTS

BoundsType = tuple[int | float, int | float, int | float, int | float]
""" Bounds of a node, represented as a tuple of 4 integers or floats. """


class NodeTypeEnum(IntEnum):
    """`nodeType` enum.

    This is a representation of the `nodeType` attribute of a DOM node.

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

    This class is a workhorse for HTML processing.

    Attributes:
        index: Index of the node in the DOM.
        parent_node: Parent node of the current node.
        parentId: ID of the parent node.
        nodeType: `nodeType` of the node.
            _See [`NodeTypeEnum`](node_types.md#conatus.utils.browser.nodes.NodeTypeEnum)._
        nodeName: `nodeName` of the node.
            _See [`ChromeDOMNodeData`](chrome_types.md#conatus.utils.browser.chrome_types.ChromeDOMNodeData)._
        nodeValue: `nodeValue` of the node.
            _See [`ChromeDOMNodeData`](chrome_types.md#conatus.utils.browser.chrome_types.ChromeDOMNodeData)._
        backendNodeId: A more stable ID for the node.
            _See [`ChromeDOMNodeData`](chrome_types.md#conatus.utils.browser.chrome_types.ChromeDOMNodeData)._
        attributes: Attributes of an Element node.
            _See [`ChromeDOMNodeData`](chrome_types.md#conatus.utils.browser.chrome_types.ChromeDOMNodeData._
        readable_attributes: Readable attributes of the node.
        bounds: Bounds of the node.
        center: Center of the node.
        inputValue: Input value of the node.
        inputChecked: Whether the input is checked.
        isClickable: Whether the node is clickable.
        optionSelected: Whether the option is selected.
        children: Children of the node.
        llm_id: ID of the node in the LLM.
        node_ref: The `NodeRef` representation of the node.
    """  # noqa: E501

    index: int

    # Parent node
    parent_node: Optional["DOMNode"]
    parentId: int | None

    # Standard DOM node properties
    nodeType: NodeTypeEnum
    nodeName: str
    nodeValue: str | None
    backendNodeId: int
    attributes: dict[str, str]
    readable_attributes: dict[str, str]
    bounds: BoundsType | None
    center: tuple[int, int] | None
    inputValue: str | None
    inputChecked: bool
    isClickable: bool
    optionSelected: bool
    children: list["DOMNode"]
    llm_id: int | None
    node_ref: NodeRef

    def __repr__(self, indent: int = 0) -> str:
        """Return a string representation of the node.

        Taken from Globot, this was mostly used to send a version
        of the HTML to LLMs. We use it to print the HTML.

        Args:
            indent: The indentation level.

        Returns:
            str: The string representation of the node.
        """
        if self.nodeName == "#text":
            return " " * indent + (self.nodeValue or "")

        attr_str = " ".join(
            [f'{k}="{v}"' for k, v in self.readable_attributes.items()]
        )
        attr_str = " " + attr_str if attr_str else ""
        open_tag = f"<{self.nodeName}{attr_str}>"
        close_tag = f"</{self.nodeName}>"

        if len(self.children) == 0:
            return (" " * indent + open_tag) + (
                close_tag if self.nodeName not in VOID_ELEMENTS else ""
            )

        # special case for elements with only one text child -> one-line element
        if len(self.children) == 1 and self.children[0].nodeName == "#text":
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
