"""Fixtures for DOM types.

These are super useful for code snippets in docstrings.
"""

from pathlib import Path

from conatus.utils.browser.dom_types.chrome import ChromeDOM


def example_chrome_dom() -> ChromeDOM:
    """Get an example Chrome DOM."""
    this_directory = Path(__file__).parent
    file = this_directory / "example.com_dom.json"
    return ChromeDOM.from_json(file)


def example_chrome_dom_inputtypes() -> ChromeDOM:
    """Get an example Chrome DOM with input and clickable elements."""
    this_directory = Path(__file__).parent
    file = this_directory / "inputtypes.com_dom.json"
    return ChromeDOM.from_json(file)
