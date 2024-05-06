"""Various types to process Chrome DOM data."""

from pydantic import BaseModel

BoundsType = tuple[int | float, int | float, int | float, int | float]
""" Bounds of a node, represented as a tuple of 4 integers or floats. """
BoundsListType = list[BoundsType]
""" List of bounds of nodes. """
DOMStrings = list[str]
""" List of DOM strings. """


class ChromeDOMIndexValueStr(BaseModel):
    """Chrome DOM index value. String version.

    This stores the index and value of a DOM node (not the same as
    an HTML node!).
    """

    index: list[int]
    value: list[str]


class ChromeDOMIndexValueInt(BaseModel):
    """Chrome DOM index value. Integer version.

    This stores the index and value of a node.
    """

    index: list[int]
    value: list[int]


class ChromeDOMIndexNoValue(BaseModel):
    """Stores the index of a node in the DOM.

    (Generally used for boolean values that don't need a specific value.)
    """

    index: list[int]


class ChromeDOMNodeData(BaseModel):
    """Chrome DOM node data. It stores the data of a node in the DOM.

    A lot of these attributes are imported directly from the Chrome DevTools
    Protocol. We use them to store the data of the nodes in the DOM.
    Not all elements are used. You might want to refer to the
    Chrome DevTools Protocol documentation: [DOMSnapshot.NodeTreeSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#type-NodeTreeSnapshot).

    The description of the attributes is copied from the previous webpage.

    Attributes:
        parentIndex: Parent node index.
        nodeType: Node's nodeType.
        shadowRootType: Type of the shadow root the Node is in.
        nodeName: Node's nodeName.
        nodeValue: Node's nodeValue.
        backendNodeId: Node's id, corresponds to `DOM.Node.backendNodeId`.
        attributes: Attributes of an Element node. Flatten name, value pairs.
        textValue: Only set for textarea elements, contains the text value.
        inputValue: Only for input elements: input's associated text value.
        inputChecked: Only for radio and checkbox: if element has been checked.
        optionSelected: Only set for option: if the element has been selected.
        contentDocumentIndex: Index of document in the list of snapshot docs.
        pseudoType: Type of a pseudo element node.
        pseudoIdentifier: Pseudo element identifier for this node.
        isClickable: Whether this DOM node responds to mouse clicks.
        currentSourceURL: The selected url for nodes with a srcset attribute.
        originURL: The url of the script (if any) that generates this node.
    """

    parentIndex: list[int]
    nodeType: list[int]
    shadowRootType: ChromeDOMIndexValueStr
    nodeName: list[int]
    nodeValue: list[int]
    backendNodeId: list[int]
    attributes: list[list[int]]
    textValue: ChromeDOMIndexValueStr
    inputValue: ChromeDOMIndexValueStr
    inputChecked: ChromeDOMIndexNoValue
    optionSelected: ChromeDOMIndexNoValue
    contentDocumentIndex: ChromeDOMIndexValueInt
    pseudoType: ChromeDOMIndexValueStr
    pseudoIdentifier: ChromeDOMIndexValueStr
    isClickable: ChromeDOMIndexNoValue
    currentSourceURL: ChromeDOMIndexValueStr
    originURL: ChromeDOMIndexValueStr


class ChromeDOMLayout(BaseModel):
    """Chrome DOM layout data.

    'Table of details of an element in the DOM tree with a LayoutObject'

    A lot of these attributes are imported directly from the Chrome DevTools
    Protocol. Not all attributes are used. You might want to refer to
    the Chrome DevTools Protocol documentation: [DOMSnapshot.LayoutTreeSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#type-LayoutTreeSnapshot).

    The description of the attributes is copied from the previous webpage.

    Attributes:
        nodeIndex: Index of corresponding node in the NodeTreeSnapshot array.
        styles: Array of indexes specifying computed style strings.
        bounds: The absolute position bounding box.
        text: Contents of the LayoutText, if any.
        stackingContexts: Stacking context information.
        paintOrders: Global paint order index.
        offsetRects: The offset rect of nodes.
        scrollRects: The scroll rect of nodes.
        clientRects: The client rect of nodes.
    """

    nodeIndex: list[int]
    styles: list[list[int]]
    bounds: BoundsListType
    text: list[int]
    stackingContexts: ChromeDOMIndexNoValue
    paintOrders: list[int]
    offsetRects: list[list[int]]
    scrollRects: list[list[int]]
    clientRects: list[list[int]]


class ChromeDOMTextBoxes(BaseModel):
    """Chrome DOM text boxes data.

    A lot of these attributes are imported directly from the Chrome DevTools
    Protocol. Not all attributes are used. You might want to refer
    to the Chrome DevTools Protocol documentation: [DOMSnapshot.TextBoxSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#type-TextBoxSnapshot)

    Note from Chrome: 'The exact layout should not be regarded as stable,
    and may change between versions.'

    Attributes:
        layoutIndex: Index into the LayoutTreeSnapshot nodes.
        bounds: The absolute position bounding box.
        start: The starting index in characters, for this post layout text.
        length: The number of characters in this post layout text.
    """

    layoutIndex: list[int]
    bounds: BoundsListType
    start: list[int]
    length: list[int]


class ChromeDOMDocument(BaseModel):
    """Chrome DOM document snapshot data.

    A lot of these attributes are imported directly from the Chrome DevTools
    Protocol. Not all attributes are used. You might want to refer
    to the Chrome DevTools Protocol documentation: [DOMSnapshot.DocumentSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#type-DocumentSnapshot)


    Attributes:
        documentURL: Document URL that Document node points to.
        title: Document title.
        baseURL: Base URL that Document node uses for URL completion.
        contentLanguage: Contains the document's content language.
        encodingName: Contains the document's character set encoding.
        publicId: DocumentType node's publicId.
        systemId: DocumentType node's systemId.
        frameId: Frame ID for document node.
        nodes: A table with dom nodes.
        layout: The nodes in the layout tree.
        textBoxes: The post-layout inline text nodes.
        scrollOffsetX: Horizontal scroll offset.
        scrollOffsetY: Vertical scroll offset.
        contentWidth: Document content width.
        contentHeight: Document content height.
    """

    documentURL: int
    title: int
    baseURL: int
    contentLanguage: int
    encodingName: int
    publicId: int
    systemId: int
    frameId: int
    scrollOffsetX: int
    scrollOffsetY: int
    contentWidth: int
    contentHeight: int
    nodes: ChromeDOMNodeData
    layout: ChromeDOMLayout
    textBoxes: ChromeDOMTextBoxes


class ChromeDOM(BaseModel):
    """Chrome DOM snapshot data.

    The Chrome DOM separates data into documents and strings. Some documents in
    the DOM point to strings. The strings are stored in the strings attribute.

    These attributes are imported directly from the Chrome DevTools
    Protocol. Not all attributes are used. You might want to refer
    to the Chrome DevTools Protocol documentation: [DOMSnapshot.captureSnapshot](https://chromedevtools.github.io/devtools-protocol/tot/DOMSnapshot/#method-captureSnapshot)

    Attributes:
        documents: List of DOM documents.
        strings: List of DOM strings.
    """

    documents: list[ChromeDOMDocument]
    strings: DOMStrings
