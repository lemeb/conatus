"""Various types to process Chrome DOM data.

**🤓 Nerd Alert**: As explained on our [`Browser` concept page](
../../explanation/browser.md), you probably don't need to use these classes
directly.

* Instead, you should use either the [`ProcessedDOM`](
  processed.md#conatus_browser.browser.dom.processed.ProcessedDOM) class, or
  its sibling class, [`DOMNode`](
  nodes.md#conatus_browser.browser.dom.nodes.DOMNode).

* To put it more visually:
  ![How the DOM is processed](../../NarrativeSlides/NarrativeSlides.034.jpeg)

But **if you need to process the Chrome DOM data directly**, follow along!

## Why use the DOM?

**The DOM is a representation of the page by the browser**. We use it for
basically everything related to the processing of the page:

* Defining the input and clickable elements;
* Extracting the text from the page;
* Extracting the layout of the page and using it to draw nodes around the
  relevant elements;
* etc.

**The DOM is _not_ HTML**: it is a representation of the page that is more
structured and easier to process. Think of it like the internals of the browser
that are used to render the page.

## Chrome DOM Snapshots

**From Chrome to Pydantic**: We ask Chrome to give us a snapshot of the DOM
when the page is loaded. The [specification](
https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/) of Chrome
DOM snapshots is a little complex. We have hardcoded that specification in
Pydantic to ensure that what we get is stable.

* The `ChromeDOM` class, as well as the other classes it relies on,
  theoretically give a comprehensive overlook of the DOM snapshot structure.

**Look at the raw JSON**: In practice, a good way to understand the structure
of the Chrome DOM is to look at a simple DOM snapshot stored in JSON. You can
find a few ones in the `conatus/utils/browser/dom/fixtures` directory. If you
want to retrieve a JSON file like these from an arbitrary webpage, you can do
this:

```python
import json

from conatus_browser.browser import Browser
from conatus_browser.browser.dom.chrome import ChromeDOM

url = "https://example.com"
file_name = "tests/tmp/example.com_dom.json"

browser = Browser()
browser.goto(url)
dom = ChromeDOM.get_snapshot(browser.b.current_page.cdp_session)
with open(file_name, "w") as f:
    json.dump(dom, f)
```

* We could spill a lot of ink explaining the structure of the DOM snapshot.
  Honestly -- look at it yourself. This documentation will make much more sense
  if you look at the raw data in parallel.

**DOMs are hard to read**: DOM snapshots are designed to be parsed quickly by a
computer, not to be easily understood by us humans. This means that they
contain a lot of references. For instance, instead of telling you the value of
a node, it gives you the index of the value in a global list of strings.
Sometimes, that index is `-1`, which means that the node doesn't have a value.

* We keep these references in the `ChromeDOM` class to keep the data as close to
  the Chrome DevTools Protocol as possible. This makes it easier to process the
  data in one pass. If you want to use the `ChromeDOM` class, you'll need to
  check for `-1`s yourself.

* We have a method, `ChromeDOM.process_nodes()`, that takes care of resolving
  these references and creating a list of [`DOMNode`s](
    nodes.md#conatus_browser.browser.dom.nodes.DOMNode).

## Additional references

* [**Chrome DevTools Protocol**](
  https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/): The
  specification of the Chrome DOM snapshot.
* [**API: Processed DOM**](processed.md): The `ProcessedDOM` class, which is a
  cleaned-up version of the Chrome DOM.
* [**API: DOM nodes**](nodes.md): The `DOMNode` class, which is a
  representation of a node in the DOM.

"""
# pyright: reportImportCycles=false, reportAny=false
# 'reportAny' because Pydantic's unset sentinel default value relies on Any

import json
import os
import typing
from pathlib import Path
from typing import Any

from conatus_common.logger import logger
from conatus_common.run_async import run_async
from playwright.async_api import CDPSession
from playwright.async_api import Page as PWPage
from pydantic import BaseModel, Field

from conatus_browser.browser.dom.nodes import (
    BoundsType,
    DOMNode,
    DOMNodeAttributes,
    NodeRef,
    NodeTypeEnum,
)

# Avoiding circular imports
if typing.TYPE_CHECKING:  # pragma: no cover
    from conatus_browser.browser.page import Page


class ChromeDOMTextBoxes(BaseModel):
    """Chrome DOM text boxes data.

    This class is largely unused in this repository.

    As a general note: attributes are imported directly from the Chrome DevTools
    Protocol. Not all attributes are used. You might want to refer
    to the Chrome DevTools Protocol documentation: [DOMSnapshot.TextBoxSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#type-TextBoxSnapshot)

    Note from Chrome: 'The exact layout should not be regarded as stable,
    and may change between versions.'

    Attributes:
        layout_index: Index into the LayoutTreeSnapshot nodes.
            _Unused by the rest of the repository._
        bounds: The absolute position bounding box.
            _Unused by the rest of the repository._
        start: The starting index in characters, for this post layout text.
            _Unused by the rest of the repository._
        length: The number of characters in this post layout text.
            _Unused by the rest of the repository._
    """

    layout_index: list[int] = Field(alias="layoutIndex")
    bounds: list[BoundsType]
    start: list[int]
    length: list[int]


class ChromeDOMIndexValue(BaseModel):
    """Chrome DOM index value.

    This stores the index and value of a DOM node. The value of instances of
    this type cannot be understood without the context of the values: they could
    be the text value of the node, the input value of the node, the URL of the
    script that generated the node, etc.

    In other words:
    - index: The index of the node in the DOM. This is a universal node
        reference.
    - value: The value of [CONTEXT] of the node, which is generally a reference
        to a string in the strings attribute of the ChromeDOM class.

    As an example (in raw form):

    ```json
    "inputValue": {
        "index": [
            101,
            184
        ],
        "value": [
            -1,
            214
        ]
    },
    ```

    It means here that:
    - The node with index 101 has no input value.
    - The node with index 184 has an input value of DOM.strings[214].
    """

    index: list[int]
    value: list[int]


class ChromeDOMIndexNoValue(BaseModel):
    """Stores the index of a node in the DOM.

    Generally used for nodes that have a boolean value, such as `input_checked`.
    """

    index: list[int]


class ChromeDOMLayout(BaseModel):
    """Chrome DOM layout data.

    This class stores the layout of the DOM. It stores the data only for nodes
    with a layout object. The first attribute of the class, `node_index`, is a
    list of indexes that point to the nodes that have a layout object. The other
    attributes are lists of the same size, which store either the values of the
    layout objects or references to the [`ChromeDOM.strings`](
    chrome.md#conatus_browser.browser.dom.chrome.ChromeDOM) attribute.

    For example:

    ```json
    "layout": {
        "node_index": [
            2,
            ...
        ],
        "styles": [
            [],
            ...
        ],
        "bounds": [
            [
                0,
                0,
                2200,
                1400
            ],
            ...
        ],
        ...
    }
    ```

    indicate that node #2 has no styles, and a bounding box of
    (0, 0, 2200, 1400).

    **General note for all ChromeDOM classes**: attributes are imported
    directly from the Chrome DevTools Protocol. Not all attributes are used.
    You might want to refer to the Chrome DevTools Protocol documentation: [
    DOMSnapshot.LayoutTreeSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#type-LayoutTreeSnapshot).

    Attributes:
        node_index: Index of corresponding node in the NodeTreeSnapshot array.
        bounds: The absolute position bounding box.
        styles: Array of indexes specifying computed style strings. This is
            a reference to [`ChromeDOM.strings`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOM)`.
            _Unused by the rest of the repository._
        text: Contents of the LayoutText, if any. The value is a reference to
            [`ChromeDOM.strings`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOM)`.
            _Unused by the rest of the repository._
        stacking_contexts: Stacking context information.
            _Unused by the rest of the repository._
        paint_orders: Global paint order index.
            _Unused by the rest of the repository._
        offset_rects: The offset rect of nodes.
            _Unused by the rest of the repository._
        scroll_rects: The scroll rect of nodes.
            _Unused by the rest of the repository._
        client_rects: The client rect of nodes.
            _Unused by the rest of the repository._
    """

    node_index: list[int] = Field(alias="nodeIndex")
    bounds: list[BoundsType]

    # Discarded attributes
    styles: list[list[int]]
    text: list[int]
    stacking_contexts: ChromeDOMIndexNoValue = Field(alias="stackingContexts")
    paint_orders: list[int] = Field(alias="paintOrders")
    offset_rects: list[BoundsType | tuple[()]] = Field(alias="offsetRects")
    scroll_rects: list[BoundsType | tuple[()]] = Field(alias="scrollRects")
    client_rects: list[BoundsType | tuple[()]] = Field(alias="clientRects")

    def get_flipped_index(self) -> dict[int, int]:
        """Get a flipped index of nodes that are in the layout.

        The original node index of the ChromeDOMLayout looks something like
        this:

        ```
        "layout": {
            "node_index": [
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

        This means that the first node in the layout is the node at index 0 in
        the DOM, and its bounds are `[0, 0, 2200, 1400]`.

        To make it easier to traverse the DOM, we flip the index. Here, the
        flipped index would be `{0: 0, 2: 1}`.

        Returns:
            dict[int, int]: Flipped index of the node index.
        """
        return {v: k for k, v in enumerate(self.node_index)}


# TODO(lemeb): Worth reconsidering some of the discarding choices here,
# in particular backendNodeId and textValue.
# CTUS-8
class ChromeDOMNodeData(BaseModel):
    """Chrome DOM node data. It stores the data of all nodes in the DOM.

    This class is made of three types of fields:

    * Lists of equivalent size, which store the data of the nodes. If these
      lists are traversed in parallel, the data of the nodes can be
      reconstructed.

        * The fields in question are `parent_index`, `node_type`, `node_name`,
        `node_value`, `attributes`, and `backend_node_id`.

    * Key-value pairs, storing data for specific nodes in the DOM. Generally,
      the key is the index of the node in the DOM (corresponding to the index in
      the lists). For more
      information, see the class [`ChromeDOMIndexValue`](
      chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMIndexValue).

        * The fields in questions are `input_value`, `shadow_root_type`,
        `text_value`, `content_document_index`, `pseudo_type`,
        `pseudo_identifier`, `current_source_url`, and `origin_url`.

    * List of indices, which store the index of the nodes in the DOM. For more
      information, see the class [`ChromeDOMIndexNoValue`](
      chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMIndexNoValue).

        * The fields in question are `input_checked`, `option_selected`, and
          `is_clickable`.

    **General note for all ChromeDOM classes**: attributes are imported
    directly from the Chrome DevTools Protocol. Not all attributes are used.
    You might want to refer to the Chrome DevTools Protocol documentation: [
    DOMSnapshot.NodeTreeSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#type-NodeTreeSnapshot).

    Attributes:
        parent_index: List of parent node indexes (one for each node).
        node_type: List of DOM node types (one for each node).
            _See [`NodeTypeEnum`](
            nodes.md#conatus_browser.browser.dom.nodes.NodeTypeEnum)._
        node_name: List of names (one for each node). The value is a reference
            to [`ChromeDOM.strings`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOM).
            For more information, see [MDN Web Docs](
            https://developer.mozilla.org/en-US/docs/Web/API/Node/nodeName).
        node_value: List of values (one for each node.) Varies depending on the
            `node_type`. The value is a reference to [`ChromeDOM.strings`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOM).
            For more information, see [MDN Web Docs](
            https://developer.mozilla.org/en-US/docs/Web/API/Node/nodeValue).
            _Might contain `-1`s._
        attributes: List of attributes of an Element node (one for each node).
            It's a list that is necessary of an even length. Each pair of
            elements is a key-value pair. _Values might contain `-1`s._
        input_value: Only for input elements: input's associated text value.
            The value is a reference to [`ChromeDOM.strings`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOM).
        input_checked: Indices of radio and checkbox elements that are checked.
        option_selected: Indices of option elements that are selected.
        is_clickable: Indices for nodes with a click event listener.
        shadow_root_type: For specific nodes: Type of the shadow root the node
            is in. For more information, see [MDN Web Docs](
            https://developer.mozilla.org/en-US/docs/Web/API/Node/shadowRoot).
            _Unused by the rest of the repository._
        backend_node_id: List of more stable IDs (one for each node).
            For more information, see [DevTools Protocol GitHub](
                https://github.com/WICG/devtools-protocol/issues/9)
            _Unused by the rest of the repository._
        text_value: Only set for textarea elements, contains the text value. The
            value is a reference to `ChromeDOM.strings`.
            _Unused by the rest of the repository._
        content_document_index: Index of document in the list of snapshot docs.
            _Unused by the rest of the repository._
        pseudo_type: Type of a pseudo element node.
            _Unused by the rest of the repository._
        pseudo_identifier: Pseudo element identifier for this node.
            _Unused by the rest of the repository._
        current_source_url: The selected url for nodes with a srcset attribute.
            _Unused by the rest of the repository._
        origin_url: The url of the script (if any) that generates this node.
            _Unused by the rest of the repository._
    """

    parent_index: list[int] = Field(alias="parentIndex")
    node_type: list[NodeTypeEnum] = Field(alias="nodeType")
    node_name: list[int] = Field(alias="nodeName")
    node_value: list[int] = Field(alias="nodeValue")
    attributes: list[list[int]]
    input_value: ChromeDOMIndexValue = Field(alias="inputValue")
    input_checked: ChromeDOMIndexNoValue = Field(alias="inputChecked")
    option_selected: ChromeDOMIndexNoValue = Field(alias="optionSelected")
    is_clickable: ChromeDOMIndexNoValue = Field(alias="isClickable")

    # Discarded by DOMNode
    backend_node_id: list[int] = Field(alias="backendNodeId")
    shadow_root_type: ChromeDOMIndexValue = Field(alias="shadowRootType")
    text_value: ChromeDOMIndexValue = Field(alias="textValue")
    content_document_index: ChromeDOMIndexValue = Field(
        alias="contentDocumentIndex"
    )
    pseudo_type: ChromeDOMIndexValue = Field(alias="pseudoType")
    pseudo_identifier: ChromeDOMIndexValue = Field(alias="pseudoIdentifier")
    current_source_url: ChromeDOMIndexValue = Field(alias="currentSourceURL")
    origin_url: ChromeDOMIndexValue = Field(alias="originURL")

    def get_flipped_input_value_index(self) -> dict[int, int]:
        """Create a flipped index of nodes that have input values.

        The original input value index of the ChromeDOMNodeData looks something
        like this:

        ```
        "input_value": {
            "index": [
                101,
                184
            ],
            "value": [
                7,
                213
            ]
        }
        ```

        This means that the first node in the input value is the node at index
        101 in the DOM, and its value is 7.

        To make it easier to traverse the DOM, we flip the index. So, the
        flipped index would be: `{101: 0, 184: 1}`.

        Returns:
            dict[int, int]: Flipped index of the input value.
        """
        return {v: k for k, v in enumerate(self.input_value.index)}


class ChromeDOMDocument(BaseModel):
    """Chrome DOM document snapshot data.

    Most of the attributes are not used. We only use the `nodes`, `layout`, and
    `text_boxes` attributes. We also use `content_width` and `content_height` to
    calculate the device pixel ratio later on.

    **General note for all ChromeDOM classes**: attributes are imported
    directly from the Chrome DevTools Protocol. Not all attributes are used.
    You might want to refer to the Chrome DevTools Protocol documentation: [
    DOMSnapshot.DocumentSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#type-DocumentSnapshot)


    Attributes:
        nodes: A table with dom nodes.
        layout: The nodes in the layout tree.
        title: Document title.
        content_width: Document content width.
        content_height: Document content height.
        document_url: Document URL that Document node points to. Generally, this
            is the URL of the page that the DOM snapshot was taken from.
        scroll_offset_x: Horizontal scroll offset.
        scroll_offset_y: Vertical scroll offset.
        base_url: Base URL that Document node uses for URL completion.
            _Unused by the rest of the repository._
        content_language: Contains the document's content language.
            _Unused by the rest of the repository._
        encoding_name: Contains the document's character set encoding.
            _Unused by the rest of the repository._
        public_id: DocumentType node's publicId.
            _Unused by the rest of the repository._
        system_id: DocumentType node's systemId.
            _Unused by the rest of the repository._
        frame_id: Frame ID for document node.
            _Unused by the rest of the repository._
        text_boxes: The post-layout inline text nodes.
            _Unused by the rest of the repository._
    """

    nodes: ChromeDOMNodeData
    layout: ChromeDOMLayout
    title: int
    content_width: int = Field(alias="contentWidth")
    content_height: int = Field(alias="contentHeight")
    document_url: int = Field(alias="documentURL")
    scroll_offset_x: int = Field(alias="scrollOffsetX")
    scroll_offset_y: int = Field(alias="scrollOffsetY")

    # Discarded attributes
    base_url: int = Field(alias="baseURL")
    content_language: int = Field(alias="contentLanguage")
    encoding_name: int = Field(alias="encodingName")
    public_id: int = Field(alias="publicId")
    system_id: int = Field(alias="systemId")
    frame_id: int = Field(alias="frameId")
    text_boxes: ChromeDOMTextBoxes = Field(alias="textBoxes")


class ChromeDOM(BaseModel):
    """Chrome DOM snapshot data.

    The DOM consists of a document (technically a list of documents, but
    usually there's only one) and a list of "strings" (e.g. text data).
    For more detail, in particular relating to the node structure, see the class
    [`ChromeDOMNodeData`][conatus_browser.browser.dom.chrome.ChromeDOMNodeData].

    **General note for all ChromeDOM classes**: attributes are imported
    directly from the Chrome DevTools Protocol. Not all attributes are used.
    You might want to refer to the Chrome DevTools Protocol documentation: [
    DOMSnapshot.captureSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#method-captureSnapshot)

    Attributes:
        documents: List of DOM documents. (There is usually only one document,
            and we only use the first one. See the [`document`](
            chrome.md#conatus_browser.browser.dom.chrome.ChromeDOM.document)
            property.)
        strings: List of DOM strings.
        snapshot: Raw DOM snapshot, as passed by the Chrome DevTools Protocol.
    """

    documents: list[ChromeDOMDocument]
    strings: list[str]
    snapshot: dict[str, Any]  # pyright: ignore[reportExplicitAny]

    # TODO(lemeb): We only use the first document. Should we be more flexible?
    # CTUS-24
    @property
    def document(self) -> ChromeDOMDocument:
        """Get the document of the Chrome DOM.

        **Important**: There is usually only one document in the Chrome DOM.
        We only use the first one.

        ```python
        from conatus_browser.browser.dom.fixtures import (
            example_chrome_dom
        )

        dom = example_chrome_dom()
        dom_document = dom.document
        title_idx = dom.document.title
        assert dom.strings[title_idx]  == "Example Domain"
        ```

        Returns:
            ChromeDOMDocument: The document of the Chrome DOM.
        """
        return self.documents[0]

    @property
    def node_data(self) -> ChromeDOMNodeData:
        """Get the node data of the Chrome DOM.

        **NOT a list of nodes**: This is a representation of the
        data as it appears in the Chrome DOM snapshot. Please see the class
        [`ChromeDOMNodeData`](
        chrome.md#conatus_browser.browser.dom.chrome.ChromeDOMNodeData) for
        more information.

        ```python
        from conatus_browser.browser.dom.fixtures import (
            example_chrome_dom_inputtypes
        )

        dom = example_chrome_dom_inputtypes()
        assert len(dom.node_data.node_name) == 198
        ```

        Returns:
            ChromeDOMNodeData: The node data of the Chrome DOM.
        """
        return self.document.nodes

    @property
    def layout(self) -> ChromeDOMLayout:
        """Get the layout of the Chrome DOM.

        ```python
        from conatus_browser.browser.dom.fixtures import (
            example_chrome_dom
        )

        dom = example_chrome_dom()
        assert len(dom.layout.node_index) == 11
        ```

        Returns:
            ChromeDOMLayout: The layout of the Chrome DOM.
        """
        return self.document.layout

    @classmethod
    async def from_page_async(cls, page: "PWPage | Page") -> "ChromeDOM":
        """Get the Chrome DOM from a Playwright or Conatus page.

        _Note_: The expected type for a Playwright page is
        `playwright.async_api._generated.Page`.

        ```python
        from conatus_browser.browser import Browser
        from conatus_browser.browser.dom.chrome import ChromeDOM

        browser = Browser()
        browser.goto("https://example.com")
        dom = ChromeDOM.from_page(browser.page)
        assert dom.strings[dom.document.title] == "Example Domain"
        ```

        Args:
            page (PWPage | Page): Page object (Playwright or Conatus).

        Returns:
            ChromeDOM: Chrome DOM of the page.
        """
        # Avoiding circular imports
        from conatus_browser.browser.page import Page

        if isinstance(page, Page):
            client = page.cdp_session
        else:
            client = await page.context.new_cdp_session(page)
        snapshot = await cls.get_snapshot_async(client)
        return cls.from_snapshot(snapshot)

    @classmethod
    def from_page(cls, page: "PWPage | Page") -> "ChromeDOM":
        """Get the Chrome DOM from a Playwright or Conatus page.

        More information can be found in the docstring of [`from_page_async`](
        #conatus_browser.browser.dom.chrome.from_page_async), the async
        sibling of this function.

        Args:
            page: The Page object (either a Playwright Page or a Conatus Page).

        Returns:
            ChromeDOM: Chrome DOM of the page.
        """
        loop = page._loop if isinstance(page, PWPage) else page.pw_page._loop  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
        return run_async(cls.from_page_async(page), loop=loop)

    @classmethod
    async def get_snapshot_async(
        cls,
        client: CDPSession,
    ) -> dict[str, Any]:  # pyright: ignore[reportExplicitAny]
        """Get the raw Chrome DOM snapshot of the page.

        _Note_: The expected type for the `client` argument is
        `playwright.async_api._generated.CDPSession`.

        ```python
        from conatus_browser.browser import Browser
        from conatus_browser.browser.dom.chrome import ChromeDOM

        browser = Browser()
        browser.goto("https://example.com")
        snapshot = ChromeDOM.get_snapshot(browser.page.cdp_session)
        title_ptr = snapshot["documents"][0]["title"]
        assert snapshot["strings"][title_ptr] == "Example Domain"
        # You can then pass this snapshot to ChromeDOM.from_snapshot:
        # dom: ChromeDOM = ChromeDOM.from_snapshot(snapshot)
        ```

        Args:
            client: CDPSession object.

        Returns:
            dict: Raw Chrome DOM of the page.
        """
        return await client.send(  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
            "DOMSnapshot.captureSnapshot",
            {
                "computedStyles": [],
                "includeDOMRects": True,
                "includePaintOrder": True,
            },
        )

    @classmethod
    def get_snapshot(cls, client: CDPSession) -> dict[str, Any]:  # pyright: ignore[reportExplicitAny]
        """Get the raw Chrome DOM snapshot of the page.

        More information can be found in the docstring of [`aget_snapshot`](
        #conatus_browser.browser.dom.chrome.aget_snapshot), the async sibling of
        this function.

        Args:
            client: CDPSession object.

        Returns:
            dict: Raw Chrome DOM of the page.
        """
        return run_async(cls.get_snapshot_async(client), loop=client._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]

    @staticmethod
    def from_snapshot(
        snapshot: dict[str, Any],  # pyright: ignore[reportExplicitAny]
    ) -> "ChromeDOM":
        """Get a Chrome DOM object from a DOM snapshot.

        ```python
        import json
        from conatus_browser.browser.dom.chrome import ChromeDOM

        file = "tests/fixtures/example.com_dom.json"
        snapshot = json.load(open(file))
        dom = ChromeDOM.from_snapshot(snapshot)
        assert dom.strings[dom.document.title] == "Example Domain"
        ```

        Args:
            snapshot (dict): Chrome DOM snapshot of the page.

        Returns:
            ChromeDOM: Chrome DOM of the page.
        """
        return ChromeDOM(
            documents=snapshot["documents"],
            strings=snapshot["strings"],
            snapshot=snapshot,
        )

    @staticmethod
    def from_json(path_or_json: Path | str) -> "ChromeDOM":
        """Get a ChromeDOM object from a snapshot JSON file.

        _Note:_ If you want to pass a raw JSON object, you should use
        [`ChromeDOM.from_snapshot`](
        chrome.md#conatus_browser.browser.dom.chrome.ChromeDOM.from_snapshot).

        ```python
        from conatus_browser.browser.dom.chrome import ChromeDOM

        file = "tests/fixtures/example.com_dom.json"
        dom = ChromeDOM.from_json(file)
        assert dom.strings[dom.document.title] == "Example Domain"
        ```

        Args:
            path_or_json: Path to the JSON file.

        Returns:
            ChromeDOM: Chrome DOM of the page.

        Raises:
            FileNotFoundError: If the file is not found.
            TypeError: If the JSON file is not a dictionary.
        """
        path = Path(path_or_json)
        if not path.exists():
            msg = f"File not found: {path}"
            raise FileNotFoundError(msg)
        with path.open() as f:
            snapshot = json.load(f)
            if not isinstance(snapshot, dict):
                msg = f"Expected a dictionary: {path}"
                raise TypeError(msg)
        return ChromeDOM.from_snapshot(snapshot)  # pyright: ignore[reportUnknownArgumentType]

    @property
    def page_title(self) -> str:
        """Get the title of the page.

        ```python
        from conatus_browser.browser.dom.fixtures import (
            example_chrome_dom
        )

        dom = example_chrome_dom()
        assert dom.page_title == "Example Domain"
        ```

        Returns:
            str: Title of the page.
        """
        return self.strings[self.document.title]

    @property
    def page_url(self) -> str:
        """Get the URL of the page.

        ```python
        from conatus_browser.browser.dom.fixtures import (
            example_chrome_dom
        )
        dom = example_chrome_dom()
        assert dom.page_url == "https://example.com/"
        ```

        Returns:
            str: URL of the page.
        """
        return self.strings[self.document.document_url]

    def get_device_pixel_ratio(self, width: float) -> float:
        """Get the device pixel ratio of the page.

        The device pixel ratio is the ratio between two types of pixels: CSS
        pixels and device pixels. Playwright knows the device pixels, and the
        Chrome DOM snapshot knows the CSS pixels. By reconciling the two, we
        can get the device pixel ratio.

        ```python
        from conatus_browser.browser.dom.fixtures import (
            example_chrome_dom,
        )

        dom = example_chrome_dom()
        width = 1100
        assert dom.get_device_pixel_ratio(width) == 2.0
        ```

        Args:
            width: The actual width of the page (generally obtained by
                Playwright's Page object). Will work with an int.

        Returns:
            float: Device pixel ratio of the page.
        """
        # The bounds of the screen are always the first element of the layout
        screen_bounds = self.document.layout.bounds[0]
        return int(screen_bounds[2]) / width

    def _rec_create_node(
        self,
        device_pixel_ratio: float,
        *,
        parent_node: DOMNode | None = None,
        index: int = 0,
    ) -> list[DOMNode]:
        """Recursively transform the Chrome DOM into a list of DOMNode objects.

        Args:
            device_pixel_ratio: Device pixel ratio of the page.
            parent_node: The parent node of the current node.
            index: Index of the current node in the DOM.

        Returns:
            list[DOMNode]: The nodes of the Chrome DOM as a list of DOMNode.
        """
        nodes: list[DOMNode] = []
        bounds: BoundsType | None = None
        offset_rects: BoundsType | None = None
        scroll_rects: BoundsType | None = None
        center, input_value = None, None
        layout_index = self.layout.get_flipped_index()
        input_value_index = self.node_data.get_flipped_input_value_index()
        is_clickable, option_selected, input_checked = False, False, False
        node_type = self.node_data.node_type[index]
        node_name = self.strings[self.node_data.node_name[index]].lower()
        node_value = (
            self.strings[self.node_data.node_value[index]].strip()
            if self.node_data.node_value[index] >= 0
            else None
        )
        attributes: dict[str, str] = {}
        attrs = self.node_data.attributes[index]
        for att1, att2 in zip(attrs[::2], attrs[1::2], strict=False):
            val = self.strings[att2] if att2 >= 0 else ""
            attributes[self.strings[att1]] = val
        identifying_attributes = DOMNodeAttributes(
            node_name=node_name,
            **{
                k: v
                for k, v in attributes.items()
                if k
                in {
                    "id",
                    "class",
                    "name",
                    "type",
                    "value",
                    "href",
                    "aria-label",
                }
            },
        )
        if index in layout_index:
            bounds_tmp = self.layout.bounds[layout_index[index]]
            bs = [int(b / device_pixel_ratio) for b in bounds_tmp]
            bounds = bs[0], bs[1], bs[2], bs[3]
            center = (
                int(bounds[0] + bounds[2] / 2),
                int(bounds[1] + bounds[3] / 2),
            )
            offset_rects = self.layout.offset_rects[layout_index[index]] or None
            scroll_rects = self.layout.scroll_rects[layout_index[index]] or None
        if index in self.node_data.is_clickable.index:
            is_clickable = True
        if index in input_value_index:
            v = self.node_data.input_value.value[input_value_index[index]]
            input_value = self.strings[v] if v >= 0 else ""
        if index in self.node_data.option_selected.index:
            option_selected = True
        if index in self.node_data.input_checked.index:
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
            offset_rects=offset_rects,
            scroll_rects=scroll_rects,
        )
        if parent_node:
            parent_node.children.append(node)
        nodes.append(node)
        child_indices = [
            i
            for i, parent in enumerate(self.node_data.parent_index)
            if parent == index
        ]
        for child_index in child_indices:
            child_nodes = self._rec_create_node(
                device_pixel_ratio,
                parent_node=node,
                index=child_index,
            )
            nodes.extend(child_nodes)
        if os.getenv("TEST_CHAOS_REMOVE_BOUNDS") == "1":
            node.bounds = None
            node.center = None
        return nodes

    def process_nodes(self, width: float) -> list[DOMNode]:
        """Process the nodes of the Chrome DOM to a list of DOMNode objects.

        ```python
        from conatus_browser.browser.dom.fixtures import (
            example_chrome_dom_inputtypes,
        )

        dom = example_chrome_dom_inputtypes()
        width = 1100
        nodes = dom.process_nodes(width)
        assert len(nodes) == 198
        ```

        Args:
            width: The width of the page. We need it to calculate the bounds
                of the nodes.

        Returns:
            list[DOMNode]: The nodes of the Chrome DOM.
        """
        device_pixel_ratio = self.get_device_pixel_ratio(width)
        logger.debug(f"Device pixel ratio: {device_pixel_ratio}")
        return self._rec_create_node(device_pixel_ratio)
