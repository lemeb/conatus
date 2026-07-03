"""A few classes that are representations for underlying HTML nodes.

The three classes are :

* [**`DOMNode`**][conatus_browser.browser.dom.nodes.DOMNode]: The
  main class that represents a node in the DOM. It is largely
  derived from [`ChromeDOMNodeData`](
  chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData),
  but is cleaner and is packaged as a tree structure. It is the last step in
  the processing of the DOM.

* [**`NodeRef`**][conatus_browser.browser.dom.nodes.NodeRef]: A
  class that is used to disambiguate between different nodes in
  the HTML. It is meant to be read from, and written to, YAML files.

* [**`NodeTypeEnum`**](
  nodes.md#conatus_browser.browser.dom.nodes.NodeTypeEnum): An enum that
  represents the `nodeType` attribute of a DOM node. It's a little nerdy, but
  can be useful when traversing the DOM.

## Additional references

* [**API: Chrome DOM classes**](chrome.md): The Chrome DOM classes, which
  `DOMNode` is derived from.
* [**API: Processed DOM**](processed.md): The `ProcessedDOM` class, which
  processes the DOM and is used in conjunction with `DOMNode`.

"""

from __future__ import annotations

import random
import sys
import uuid
from enum import IntEnum

from pydantic import BaseModel, Field, computed_field

from conatus_browser.browser.dom.html_elements import VOID_ELEMENTS

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

BoundsType = tuple[int | float, int | float, int | float, int | float]
"""Bounds of a node, represented as a tuple of 4 integers or floats.

Note that the bounds might mean different things depending on the context!
Sometimes, the format is: `(x, y, width, height)` where `(x, y)` is the
top-left corner and `(width, height)` is the width and height of the node.

Other times, the format is: `(x1, y1, x2, y2)` where `(x1, y1)` is the
top-left corner and `(x2, y2)` is the bottom-right corner.
"""

# TODO(lemeb): Examples for the DOM types classes
# CTUS-25


class NodeTypeEnum(IntEnum):
    """`nodeType` enum.

    This is a representation of the `nodeType` attribute of a DOM node.
    `nodeType` can be something like an Element, an Attribute, a Text node,
    a Document node, etc. Not all nodes are created equal.

    More information on `nodeType` can be found on the
    [MDN Web Docs](https://developer.mozilla.org/en-US/docs/Web/API/Node/nodeType).
    The descriptions below are taken from the MDN Web Docs.
    """

    Element = 1
    """An Element node like `<p>` or `<div>`."""
    Attribute = 2
    """An Attribute of an Element."""
    Text = 3
    """The actual Text inside an Element or Attr."""
    Cdata_section = 4
    """A CDATASection, such as `<!CDATA[[ … ]]>` (It's for unescaped text.)"""
    Comment = 8
    """A Comment node."""
    Document = 9
    """A Document node."""
    Document_type = 10
    """A DocumentType node, such as `<!DOCTYPE html>`."""
    Document_fragment = 11
    """A DocumentFragment node."""


class DOMNodeAttributes(BaseModel):
    """Significant attributes of a DOM node.

    We curate the most important attributes of a DOM node.

    We use this class to make it easier to access the most important
    attributes of a DOM node.
    """

    id: str | None = None
    href: str | None = None
    class_name: str | None = Field(alias="class", default=None)
    type: str | None = None
    name: str | None = None
    value: str | None = None
    aria_label: str | None = Field(alias="aria-label", default=None)
    node_name: str | None = None

    @override
    def __hash__(self) -> int:
        """Hash the node.

        We use the `uid` field to hash the node.

        Returns:
            int: The hash of the node.
        """
        return (
            hash(self.href)
            ^ hash(self.class_name)
            ^ hash(self.type)
            ^ hash(self.name)
            ^ hash(self.value)
            ^ hash(self.aria_label)
            ^ hash(self.node_name)
        )


class DOMNode(BaseModel):
    """Node in the DOM.

    **🐴 A workhorse for HTML handling:** `DOMNode` is meant to be the primary
    interface for developers who need to manipulate the DOM. It is a tree
    structure that is derived from [`ChromeDOMNodeData`](
    chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData) and its
    associated classes. To put it visually, we are at the right-most part of the diagram below:

    ![How the DOM is processed](../../NarrativeSlides/NarrativeSlides.034.jpeg)

    * The `DOMNode` is generally used in conjunction with the[`ProcessedDOM`](
      processed.md#conatus_browser.browser.dom.processed.ProcessedDOM) class, our
      other workhorse for DOM handling.

    **DOM node ≠ HTML node**: The DOM, as a tree structure, is quite different
    from the HTML. For instance, a tag like `<div>Hi</div>` is represented by
    two nodes in the DOM: one for the `div` tag and one for the text inside it.
    For more information, see the [MDN Web Docs](https://developer.mozilla.org/en-US/docs/Web/API/Document_Object_Model/Introduction).

    ```python
    from conatus_browser.browser.dom.nodes import DOMNode, NodeTypeEnum
    from conatus_browser.browser.dom.fixtures import (
        example_chrome_dom_inputtypes,
    )

    inputtypes_dom = example_chrome_dom_inputtypes()
    width = 1100
    node: DOMNode = inputtypes_dom.process_nodes(width)[78]
    assert node.node_name == "div"
    assert node.is_clickable == False
    assert node.identifying_attributes.class_name == "header__buttons"
    assert node.center == (730, 39)
    assert len(node.children) == 3
    assert node.node_type == NodeTypeEnum.Element
    ```

    Attributes: Attributes specific to `DOMNode`:
        index: Index of the node in the DOM.
        parent_node: Parent node of the current node.
        children: Children of the node.
        identifying_attributes: Identifying attributes of the node. In practice,
            this is a filter over the following `attributes`: "id", "class",
            "name", "type", and "value". This is useful for disambiguation.
        bounds: Bounds of the node.
        center: Center of the node.
        llm_id: ID of the node in the LLM. Only nodes representing elements
            that are clickable or inputs, and that are visible on the screen
            have an LLM ID.
        node_ref: The [`NodeRef`](
            nodes.md#conatus_browser.browser.dom.nodes.NodeRef)
            representation of the node.
        uid: Unique identifier for the node. Used for hashing.

    Attributes: Attributes inherited from `ChromeDOM`:
        node_type: `nodeType` of the node.
            _See [`NodeTypeEnum`][conatus_browser.browser.dom.nodes.NodeTypeEnum]._
        node_name: `nodeName` of the node.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData)_.
        node_value: `nodeValue` of the node.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData)_.
        attributes: Attributes of an Element node.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData)_.
        input_value: Input value of the node (if input node).
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData)_.
        input_checked: Whether the input is checked.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData)_.
        is_clickable: Whether the node is clickable.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData)_.
        option_selected: Whether the option is selected.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData)_.
        offset_rects: Offset rects of the node.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData)_.
        scroll_rects: Scroll rects of the node.
            _See [`ChromeDOMNodeData`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData)_.
    """  # noqa: E501

    # Calculated
    index: int
    parent_node: DOMNode | None
    identifying_attributes: DOMNodeAttributes
    bounds: BoundsType | None
    center: tuple[int, int] | None
    children: list[DOMNode]
    llm_id: int | None
    node_ref: NodeRef

    # Inherited from ChromeDOMNodeData
    node_type: NodeTypeEnum
    node_name: str
    node_value: str | None
    attributes: dict[str, str]
    input_value: str | None
    input_checked: bool
    is_clickable: bool
    option_selected: bool
    offset_rects: BoundsType | None
    scroll_rects: BoundsType | None

    uid_: str | None = None

    @computed_field  # type: ignore[prop-decorator]
    @property
    def uid(self) -> str:
        """Unique identifier for the node.

        Returns:
            str: The unique identifier for the node.
        """
        seed = (
            hash(self.identifying_attributes)
            ^ hash(self.node_name)
            ^ hash(self.node_value)
            ^ hash(tuple(self.attributes.items()))
            ^ hash(self.input_value)
            ^ hash(self.input_checked)
            ^ hash(self.bounds)
            ^ hash(self.center)
            ^ hash(self.node_ref)
        )
        random.seed(seed)
        # Reference: https://nathanielknight.ca/articles/consistent_random_uuids_in_python.html
        self.uid_ = str(
            uuid.UUID(
                bytes=bytes(random.getrandbits(8) for _ in range(16)), version=4
            )
        )
        return self.uid_

    @uid.setter
    def uid(self, value: str) -> None:
        """Set the unique identifier for the node.

        This is used to set the unique identifier for the node when
        loading from YAML.

        Args:
            value: The unique identifier for the node.
        """
        self.uid_ = value

    # TODO(lemeb): Add tag_type and potential other interesting things
    # to the DOMNode for easier processing
    # CTUS-21

    # TODO(lemeb): Change the representation to something more
    # developer-friendly
    # CTUS-20
    @override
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

        identifying_attributes: dict[str, str] = (
            self.identifying_attributes.model_dump(
                exclude_none=True,
                by_alias=True,
                exclude={"node_name", "uid", "uid_"},
            )
        )
        attr_str = " ".join(
            [f'{k}="{v}"' for k, v in identifying_attributes.items()]
        )
        attr_str = " " + attr_str if (attr_str not in {"", "{}"}) else ""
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

    @override
    def __str__(self) -> str:
        """Return a string representation of the node.

        Returns:
            str: The string representation of the node.
        """
        return self.__repr__()

    def on_screen(self, screen_bounds: BoundsType) -> bool:
        """Check if the node (or one of its children) is on screen.

        Args:
            screen_bounds: Bounds of the screen as (x1, y1, x2, y2) where
                x1,y1 is the top-right corner and x2,y2 is the bottom-right
                corner.

        Returns:
            bool: Whether the node is on screen.
        """
        if len(self.children) > 0:
            return any(
                child.on_screen(screen_bounds) for child in self.children
            )

        if self.bounds is None or self.bounds[2] * self.bounds[3] == 0:
            return False

        x, y, w, h = self.bounds
        screen_x1, screen_y1, screen_x2, screen_y2 = screen_bounds

        return (
            x < screen_x2  # node's left edge is left of screen's right edge
            and (x + w) > screen_x1  # node's right is right of screen's left
            and y < screen_y2  # node's top is above screen's bottom
            and (y + h) > screen_y1  # node's bottom is below screen's top
        )

    @property
    def inner_text(self) -> str:
        """Get the inner text of the node.

        This will return the text inside the node, as well as the text
        inside its children.

        Returns:
            str: The inner text of the node.
        """
        if self.node_type == NodeTypeEnum.Text:
            return self.node_value or ""

        return "".join([child.inner_text for child in self.children])

    @override
    def __hash__(self) -> int:
        """Hash the node.

        We use the `uid` field to hash the node.

        Returns:
            int: The hash of the node.
        """
        return hash(self.uid)

    @property
    def class_names(self) -> list[str]:
        """Get the class names of the node.

        Returns:
            list[str]: The class names of the node.
        """
        return self.attributes.get("class", "").split(" ")

    @override
    def __eq__(self, other: DOMNode | object) -> bool:
        """Check if the node is equal to another node.

        Returns:
            bool: Whether the node is equal to another node.
        """
        if not isinstance(other, DOMNode):
            return False
        return self.uid == other.uid


class NodeRef(BaseModel):
    """Edited representation of a node in the HTML.

    `NodeRef` is used to disambiguate between different nodes in the HTML.
    If needed, we write it as YAML in the recipe folders.

    ```python
    from conatus_browser.browser.dom.nodes import NodeRef, DOMNode
    from conatus_browser.browser.dom.fixtures import (
        example_chrome_dom_inputtypes,
    )

    inputtypes_dom = example_chrome_dom_inputtypes()
    width = 1100
    node: DOMNode = inputtypes_dom.process_nodes(width)[78]
    node_ref: NodeRef = node.node_ref
    assert node_ref.id == None
    assert node_ref.class_name == "header__buttons"
    assert node_ref.onclick == None
    # etc.
    ```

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

    @override
    def __hash__(self) -> int:
        """Hash the node.

        We use the `uid` field to hash the node.

        Returns:
            int: The hash of the node.
        """
        return (
            hash(self.href)
            ^ hash(self.class_name)
            ^ hash(self.type)
            ^ hash(self.bounds)
            ^ hash(self.center)
            ^ hash(self.onclick)
        )
