"""A few classes that are representations for underlying HTML nodes.

The three classes are :

* `DOMNode`: The main class that represents a node in the DOM. It is largely
  derived from [`ChromeDOMNodeData`](
    chrome_types.md#conatus.utils.browser.dom.chrome_types.ChromeDOMNodeData),
    but
  is cleaner and is packaged as a tree structure.

* `NodeRef`: A class that is used to disambiguate between different nodes in
  the HTML. It is meant to be read from, and written to, YAML files.

* `NodeTypeEnum`: An enum that represents the `nodeType` attribute of a DOM
  node. It's a little nerdy, but can be useful when traversing the DOM.
"""
