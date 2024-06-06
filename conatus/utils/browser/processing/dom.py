"""Utilities to process the DOM.

This module is to be used in conjunction with the variety of modules in the
`conatus.utils.browser.dom_types` package:

* [`nodes`](nodes.md): Contains the `NodeRef` and `DOMNode` classes.
* [`chrome_types`](chrome.md): Contains the various classes that are
  are representation of the data we get from the Chrome DevTools Protocol.

The functions in this module belong to a few categories:

* **Acquire the Chrome DOM**: Functions to get the Chrome DOM from the browser
  or a JSON file (which is useful for testing). We differentiate the raw Chrome
  snapshot (which is a dictionary) from the [Chrome DOM](chrome.md) (which is a
  collection of Pydantic classes).

* **Retrieve information from the Chrome DOM**: Functions to get information
  from the DOM, such as the title, URL, device pixel ratio, or the elements in
  the DOM that can be inputted or clicked. There are sometimes equivalent
  functions in the `Browser` class if you don't want to manipulate the DOM
  directly. Under the hood, the `Browser` class uses these functions.

* **Create DOM nodes**: Functions to create the list of [`DOMNode`s](
  nodes.md#conatus.utils.browser.dom_types.nodes.DOMNode) from the Chrome DOM
  snapshot.

Visually, the process of getting from a raw Chrome snapshot to a clean list
of `DOMNode`s is as follows:

![How the DOM is processed](../../NarrativeSlides/NarrativeSlides.034.jpeg)

"""

# TODO (lemeb): Implement `age_title` and `get_page_url` in the `Browser`
# class.
# CTUS-26

from pathlib import Path

from conatus.utils.browser.dom_types.chrome import (
    ChromeDOM,
)

#############################################
# Acquire the ChromeDOM                     #
#############################################


def _example_chrome_dom() -> ChromeDOM:
    """Get an example Chrome DOM."""
    this_directory = Path(__file__).parent
    file = this_directory / "../../../../tests/fixtures/example.com_dom.json"
    return ChromeDOM.from_json(file)


def _example_chrome_dom_inputtypes() -> ChromeDOM:
    """Get an example Chrome DOM with input and clickable elements."""
    this_directory = Path(__file__).parent
    file = this_directory / "../../../../tests/fixtures/inputtypes.com_dom.json"
    return ChromeDOM.from_json(file)
