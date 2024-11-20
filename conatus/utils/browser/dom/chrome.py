"""Various types to process Chrome DOM data.

**🤓 Nerd Alert**: As explained on our [`Browser` concept page](
../../explanation/browser.md), you probably don't need to use these classes
directly.

* Instead, you should use either the [`ProcessedDOM`](
  processed.md#conatus.utils.browser.dom.processed.ProcessedDOM) class, or
  its sibling class, [`DOMNode`](
  nodes.md#conatus.utils.browser.dom.nodes.DOMNode).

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

from conatus.utils.browser import Browser
from conatus.utils.browser.dom.chrome import ChromeDOM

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
    nodes.md#conatus.utils.browser.dom.nodes.DOMNode).

## Additional references

* [**Chrome DevTools Protocol**](
  https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/): The
  specification of the Chrome DOM snapshot.
* [**API: Processed DOM**](processed.md): The `ProcessedDOM` class, which is a
  cleaned-up version of the Chrome DOM.
* [**API: DOM nodes**](nodes.md): The `DOMNode` class, which is a
  representation of a node in the DOM.

"""
# pyright: reportImportCycles=false

import json
import os
import typing
from pathlib import Path
from typing import Any

from playwright.sync_api._generated import (
    CDPSession,
)
from playwright.sync_api._generated import (
    Page as PWPage,
)
from pydantic import BaseModel

from conatus.utils.browser.dom.nodes import (
    BoundsType,
    DOMNode,
    NodeRef,
    NodeTypeEnum,
)

# Avoiding circular imports
if typing.TYPE_CHECKING:  # pragma: no cover
    from conatus.utils.browser.page import Page


class ChromeDOMTextBoxes(BaseModel):
    """Chrome DOM text boxes data.

    This class is largely unused in this repository.

    As a general note: attributes are imported directly from the Chrome DevTools
    Protocol. Not all attributes are used. You might want to refer
    to the Chrome DevTools Protocol documentation: [DOMSnapshot.TextBoxSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#type-TextBoxSnapshot)

    Note from Chrome: 'The exact layout should not be regarded as stable,
    and may change between versions.'

    Attributes:
        layoutIndex: Index into the LayoutTreeSnapshot nodes.
            _Unused by the rest of the repository._
        bounds: The absolute position bounding box.
            _Unused by the rest of the repository._
        start: The starting index in characters, for this post layout text.
            _Unused by the rest of the repository._
        length: The number of characters in this post layout text.
            _Unused by the rest of the repository._
    """

    layoutIndex: list[int]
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

    Generally used for nodes that have a boolean value, such as `inputChecked`.
    """

    index: list[int]


class ChromeDOMLayout(BaseModel):
    """Chrome DOM layout data.

    This class stores the layout of the DOM. It stores the data only for nodes
    with a layout object. The first attribute of the class, `nodeIndex`, is a
    list of indexes that point to the nodes that have a layout object. The other
    attributes are lists of the same size, which store either the values of the
    layout objects or references to the [`ChromeDOM.strings`](
    chrome.md#conatus.utils.browser.dom.chrome.ChromeDOM) attribute.

    For example:

    ```json
    "layout": {
        "nodeIndex": [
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
        nodeIndex: Index of corresponding node in the NodeTreeSnapshot array.
        bounds: The absolute position bounding box.
        styles: Array of indexes specifying computed style strings. This is
            a reference to [`ChromeDOM.strings`](
            chrome.md#conatus.utils.browser.dom.chrome.ChromeDOM)`.
            _Unused by the rest of the repository._
        text: Contents of the LayoutText, if any. The value is a reference to
            [`ChromeDOM.strings`](
            chrome.md#conatus.utils.browser.dom.chrome.ChromeDOM)`.
            _Unused by the rest of the repository._
        stackingContexts: Stacking context information.
            _Unused by the rest of the repository._
        paintOrders: Global paint order index.
            _Unused by the rest of the repository._
        offsetRects: The offset rect of nodes.
            _Unused by the rest of the repository._
        scrollRects: The scroll rect of nodes.
            _Unused by the rest of the repository._
        clientRects: The client rect of nodes.
            _Unused by the rest of the repository._
    """

    nodeIndex: list[int]
    bounds: list[BoundsType]

    # Discarded attributes
    styles: list[list[int]]
    text: list[int]
    stackingContexts: ChromeDOMIndexNoValue
    paintOrders: list[int]
    offsetRects: list[list[int]]
    scrollRects: list[list[int]]
    clientRects: list[list[int]]

    def get_flipped_index(self) -> dict[int, int]:
        """Get a flipped index of nodes that are in the layout.

        The original node index of the ChromeDOMLayout looks something like
        this:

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

        This means that the first node in the layout is the node at index 0 in
        the DOM, and its bounds are `[0, 0, 2200, 1400]`.

        To make it easier to traverse the DOM, we flip the index. Here, the
        flipped index would be `{0: 0, 2: 1}`.

        Returns:
            dict[int, int]: Flipped index of the node index.
        """
        return {v: k for k, v in enumerate(self.nodeIndex)}


# TODO(lemeb): Worth reconsidering some of the discarding choices here,
# in particular backendNodeId and textValue.
# CTUS-8
class ChromeDOMNodeData(BaseModel):
    """Chrome DOM node data. It stores the data of all nodes in the DOM.

    This class is made of three types of fields:

    * Lists of equivalent size, which store the data of the nodes. If these
      lists are traversed in parallel, the data of the nodes can be
      reconstructed.

        * The fields in question are `parentIndex`, `nodeType`, `nodeName`,
        `nodeValue`, `attributes`, and `backendNodeId`.

    * Key-value pairs, storing data for specific nodes in the DOM. Generally,
      the key is the index of the node in the DOM (corresponding to the index in
      the lists). For more
      information, see the class [`ChromeDOMIndexValue`](
      chrome.md#conatus.utils.browser.dom.chrome.ChromeDOMIndexValue).

        * The fields in questions are `inputValue`, `shadowRootType`,
        `textValue`, `contentDocumentIndex`, `pseudoType`, `pseudoIdentifier`,
        `currentSourceURL`, and `originURL`.

    * List of indices, which store the index of the nodes in the DOM. For more
      information, see the class [`ChromeDOMIndexNoValue`](
      chrome.md#conatus.utils.browser.dom.chrome.ChromeDOMIndexNoValue).

        * The fields in question are `inputChecked`, `optionSelected`, and
          `isClickable`.

    **General note for all ChromeDOM classes**: attributes are imported
    directly from the Chrome DevTools Protocol. Not all attributes are used.
    You might want to refer to the Chrome DevTools Protocol documentation: [
    DOMSnapshot.NodeTreeSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#type-NodeTreeSnapshot).

    Attributes:
        parentIndex: List of parent node indexes (one for each node).
        nodeType: List of DOM node types (one for each node).
            _See [`NodeTypeEnum`](
            nodes.md#conatus.utils.browser.dom.nodes.NodeTypeEnum)._
        nodeName: List of names (one for each node). The value is a reference to
            [`ChromeDOM.strings`](
            chrome.md#conatus.utils.browser.dom.chrome.ChromeDOM).
            For more information, see [MDN Web Docs](
            https://developer.mozilla.org/en-US/docs/Web/API/Node/nodeName).
        nodeValue: List of values (one for each node.) Varies depending on the
            `nodeType`. The value is a reference to [`ChromeDOM.strings`](
            chrome.md#conatus.utils.browser.dom.chrome.ChromeDOM).
            For more information, see [MDN Web Docs](
            https://developer.mozilla.org/en-US/docs/Web/API/Node/nodeValue).
            _Might contain `-1`s._
        attributes: List of attributes of an Element node (one for each node).
            It's a list that is necessary of an even length. Each pair of
            elements is a key-value pair. _Values might contain `-1`s._
        inputValue: Only for input elements: input's associated text value.
            The value is a reference to [`ChromeDOM.strings`](
            chrome.md#conatus.utils.browser.dom.chrome.ChromeDOM).
        inputChecked: Indices of radio and checkbox elements that are checked.
        optionSelected: Indices of option elements that are selected.
        isClickable: Indices for nodes with a click event listener.
        shadowRootType: For specific nodes: Type of the shadow root the node is
            in. For more information, see [MDN Web Docs](
            https://developer.mozilla.org/en-US/docs/Web/API/Node/shadowRoot).
            _Unused by the rest of the repository._
        backendNodeId: List of more stable IDs (one for each node).
            For more information, see [DevTools Protocol GitHub](
                https://github.com/WICG/devtools-protocol/issues/9)
            _Unused by the rest of the repository._
        textValue: Only set for textarea elements, contains the text value. The
            value is a reference to `ChromeDOM.strings`.
            _Unused by the rest of the repository._
        contentDocumentIndex: Index of document in the list of snapshot docs.
            _Unused by the rest of the repository._
        pseudoType: Type of a pseudo element node.
            _Unused by the rest of the repository._
        pseudoIdentifier: Pseudo element identifier for this node.
            _Unused by the rest of the repository._
        currentSourceURL: The selected url for nodes with a srcset attribute.
            _Unused by the rest of the repository._
        originURL: The url of the script (if any) that generates this node.
            _Unused by the rest of the repository._
    """

    parentIndex: list[int]
    nodeType: list[NodeTypeEnum]
    nodeName: list[int]
    nodeValue: list[int]
    attributes: list[list[int]]
    inputValue: ChromeDOMIndexValue
    inputChecked: ChromeDOMIndexNoValue
    optionSelected: ChromeDOMIndexNoValue
    isClickable: ChromeDOMIndexNoValue

    # Discarded by DOMNode
    backendNodeId: list[int]
    shadowRootType: ChromeDOMIndexValue
    textValue: ChromeDOMIndexValue
    contentDocumentIndex: ChromeDOMIndexValue
    pseudoType: ChromeDOMIndexValue
    pseudoIdentifier: ChromeDOMIndexValue
    currentSourceURL: ChromeDOMIndexValue
    originURL: ChromeDOMIndexValue

    def get_flipped_input_value_index(self) -> dict[int, int]:
        """Create a flipped index of nodes that have input values.

        The original input value index of the ChromeDOMNodeData looks something
        like this:

        ```
        "inputValue": {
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
        return {v: k for k, v in enumerate(self.inputValue.index)}


class ChromeDOMDocument(BaseModel):
    """Chrome DOM document snapshot data.

    Most of the attributes are not used. We only use the `nodes`, `layout`, and
    `textBoxes` attributes. We also use `contentWidth` and `contentHeight` to
    calculate the device pixel ratio later on.

    **General note for all ChromeDOM classes**: attributes are imported
    directly from the Chrome DevTools Protocol. Not all attributes are used.
    You might want to refer to the Chrome DevTools Protocol documentation: [
    DOMSnapshot.DocumentSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#type-DocumentSnapshot)


    Attributes:
        nodes: A table with dom nodes.
        layout: The nodes in the layout tree.
        contentWidth: Document content width.
        contentHeight: Document content height.
        documentURL: Document URL that Document node points to. Generally, this
            is the URL of the page that the DOM snapshot was taken from.
        title: Document title.
        baseURL: Base URL that Document node uses for URL completion.
            _Unused by the rest of the repository._
        contentLanguage: Contains the document's content language.
            _Unused by the rest of the repository._
        encodingName: Contains the document's character set encoding.
            _Unused by the rest of the repository._
        publicId: DocumentType node's publicId.
            _Unused by the rest of the repository._
        systemId: DocumentType node's systemId.
            _Unused by the rest of the repository._
        frameId: Frame ID for document node.
            _Unused by the rest of the repository._
        textBoxes: The post-layout inline text nodes.
            _Unused by the rest of the repository._
        scrollOffsetX: Horizontal scroll offset.
            _Unused by the rest of the repository._
        scrollOffsetY: Vertical scroll offset.
            _Unused by the rest of the repository._
    """

    nodes: ChromeDOMNodeData
    layout: ChromeDOMLayout
    contentWidth: int
    contentHeight: int
    documentURL: int
    title: int

    # Discarded attributes
    baseURL: int
    contentLanguage: int
    encodingName: int
    publicId: int
    systemId: int
    frameId: int
    textBoxes: ChromeDOMTextBoxes
    scrollOffsetX: int
    scrollOffsetY: int


class ChromeDOM(BaseModel):
    """Chrome DOM snapshot data.

    The DOM consists of a document (technically a list of documents, but
    usually there's only one) and a list of "strings" (e.g. text data).
    For more detail, in particular relating to the node structure, see the class
    [`ChromeDOMNodeData`](chrome.md#conatus.utils.browser.dom.chrome.ChromeDOMNodeData).

    **General note for all ChromeDOM classes**: attributes are imported
    directly from the Chrome DevTools Protocol. Not all attributes are used.
    You might want to refer to the Chrome DevTools Protocol documentation: [
    DOMSnapshot.captureSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#method-captureSnapshot)

    Attributes:
        documents: List of DOM documents. (There is usually only one document,
            and we only use the first one. See the [`document`](
            chrome.md#conatus.utils.browser.dom.chrome.ChromeDOM.document)
            property.)
        strings: List of DOM strings.
        snapshot: Raw DOM snapshot, as passed by the Chrome DevTools Protocol.
    """

    documents: list[ChromeDOMDocument]
    strings: list[str]
    snapshot: dict[str, Any]

    # TODO(lemeb): We only use the first document. Should we be more flexible?
    # CTUS-24
    @property
    def document(self) -> ChromeDOMDocument:
        """Get the document of the Chrome DOM.

        **Important**: There is usually only one document in the Chrome DOM.
        We only use the first one.

        ```python
        from conatus.utils.browser.dom.fixtures import (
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
        chrome.md#conatus.utils.browser.dom.chrome.ChromeDOMNodeData) for
        more information.

        ```python
        from conatus.utils.browser.dom.fixtures import (
            example_chrome_dom_inputtypes
        )

        dom = example_chrome_dom_inputtypes()
        assert len(dom.node_data.nodeName) == 198
        ```

        Returns:
            ChromeDOMNodeData: The node data of the Chrome DOM.
        """
        return self.document.nodes

    @property
    def layout(self) -> ChromeDOMLayout:
        """Get the layout of the Chrome DOM.

        ```python
        from conatus.utils.browser.dom.fixtures import (
            example_chrome_dom
        )

        dom = example_chrome_dom()
        assert len(dom.layout.nodeIndex) == 11
        ```

        Returns:
            ChromeDOMLayout: The layout of the Chrome DOM.
        """
        return self.document.layout

    @staticmethod
    def from_page(page: "PWPage | Page") -> "ChromeDOM":
        """Get the Chrome DOM from a Playwright or Conatus page.

        _Note_: The expected type for a Playwright page is
        `playwright.sync_api._generated.Page`.

        ```python
        from conatus.utils.browser import Browser
        from conatus.utils.browser.dom.chrome import ChromeDOM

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
        from conatus.utils.browser.page import Page

        if isinstance(page, Page):
            client = page.cdp_session
        else:
            client = page.context.new_cdp_session(page)
        snapshot = ChromeDOM.get_snapshot(client)
        return ChromeDOM.from_snapshot(snapshot)

    @staticmethod
    def get_snapshot(
        client: CDPSession,
    ) -> dict[str, Any]:
        """Get the raw Chrome DOM snapshot of the page.

        _Note_: The expected type for the `client` argument is
        `playwright.sync_api._generated.CDPSession`.

        ```python
        from conatus.utils.browser import Browser
        from conatus.utils.browser.dom.chrome import ChromeDOM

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
        return client.send(  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
            "DOMSnapshot.captureSnapshot",
            {
                "computedStyles": [],
                "includeDOMRects": True,
                "includePaintOrder": True,
            },
        )

    @staticmethod
    def from_snapshot(snapshot: dict[str, Any]) -> "ChromeDOM":
        """Get a Chrome DOM object from a DOM snapshot.

        ```python
        import json
        from conatus.utils.browser.dom.chrome import ChromeDOM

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
            documents=snapshot["documents"],  # pyright: ignore[reportAny]
            strings=snapshot["strings"],  # pyright: ignore[reportAny]
            snapshot=snapshot,
        )

    @staticmethod
    def from_json(path_or_json: Path | str) -> "ChromeDOM":
        """Get a ChromeDOM object from a snapshot JSON file.

        _Note:_ If you want to pass a raw JSON object, you should use
        [`ChromeDOM.from_snapshot`](
        chrome.md#conatus.utils.browser.dom.chrome.ChromeDOM.from_snapshot).

        ```python
        from conatus.utils.browser.dom.chrome import ChromeDOM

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
            snapshot = json.load(f)  # pyright: ignore[reportAny]
            if not isinstance(snapshot, dict):
                msg = f"Expected a dictionary: {path}"
                raise TypeError(msg)
        return ChromeDOM.from_snapshot(snapshot)  # pyright: ignore[reportUnknownArgumentType]

    @property
    def page_title(self) -> str:
        """Get the title of the page.

        ```python
        from conatus.utils.browser.dom.fixtures import (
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
        from conatus.utils.browser.dom.fixtures import (
            example_chrome_dom
        )
        dom = example_chrome_dom()
        assert dom.page_url == "https://example.com/"
        ```

        Returns:
            str: URL of the page.
        """
        return self.strings[self.document.documentURL]

    def get_device_pixel_ratio(self, width: float) -> float:
        """Get the device pixel ratio of the page.

        The device pixel ratio is the ratio between two types of pixels: CSS
        pixels and device pixels. Playwright knows the device pixels, and the
        Chrome DOM snapshot knows the CSS pixels. By reconciling the two, we
        can get the device pixel ratio.

        ```python
        from conatus.utils.browser.dom.fixtures import (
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
        center, input_value = None, None
        layout_index = self.layout.get_flipped_index()
        input_value_index = self.node_data.get_flipped_input_value_index()
        is_clickable, option_selected, input_checked = False, False, False
        node_type = self.node_data.nodeType[index]
        node_name = self.strings[self.node_data.nodeName[index]].lower()
        node_value = (
            self.strings[self.node_data.nodeValue[index]].strip()
            if self.node_data.nodeValue[index] >= 0
            else None
        )
        attributes: dict[str, str] = {}
        attrs = self.node_data.attributes[index]
        for att1, att2 in zip(attrs[::2], attrs[1::2], strict=False):
            val = self.strings[att2] if att2 >= 0 else ""
            attributes[self.strings[att1]] = val
        identifying_attributes = {
            k: v
            for k, v in attributes.items()
            if k in {"id", "class", "name", "type", "value"}
        }
        if index in layout_index:
            bounds_tmp = self.layout.bounds[layout_index[index]]
            bs = [int(b / device_pixel_ratio) for b in bounds_tmp]
            bounds = bs[0], bs[1], bs[2], bs[3]
            center = (
                int(bounds[0] + bounds[2] / 2),
                int(bounds[1] + bounds[3] / 2),
            )
        if index in self.node_data.isClickable.index:
            is_clickable = True
        if index in input_value_index:
            v = self.node_data.inputValue.value[input_value_index[index]]
            input_value = self.strings[v] if v >= 0 else ""
        if index in self.node_data.optionSelected.index:
            option_selected = True
        if index in self.node_data.inputChecked.index:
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
            for i, parent in enumerate(self.node_data.parentIndex)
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
        from conatus.utils.browser.dom.fixtures import (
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
        return self._rec_create_node(device_pixel_ratio)
