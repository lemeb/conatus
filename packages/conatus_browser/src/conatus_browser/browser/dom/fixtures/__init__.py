"""Fixtures for DOM types.

These are useful for code snippets in docstrings.
"""

from pathlib import Path

from conatus_browser.browser.dom.chrome import ChromeDOM


def example_chrome_dom() -> ChromeDOM:
    """Get an example Chrome DOM.

    Returns:
        The example Chrome DOM.
    """
    this_directory = Path(__file__).parent
    file = this_directory / "example.com_dom.json"
    return ChromeDOM.from_json(file)


def example_chrome_dom_inputtypes() -> ChromeDOM:
    """Get an example Chrome DOM with input and clickable elements.

    Returns:
        The example Chrome DOM.
    """
    this_directory = Path(__file__).parent
    file = this_directory / "inputtypes.com_dom.json"
    return ChromeDOM.from_json(file)
