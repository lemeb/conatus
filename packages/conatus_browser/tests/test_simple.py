"""Import smoke tests for conatus_browser.

Member CI runs these against the INSTALLED wheel (fresh venv, not the
workspace checkout), so keep them dependency-light: they guard that the
wheel installs and imports standalone. The full cross-member test suite
lives in the ROOT `tests/` and is root CI's job.

No browser is ever launched here: the assertions only touch classes.
"""

from __future__ import annotations

import conatus_browser
from conatus_browser.browser.config import BrowserConfig
from conatus_browser.browser.full import FullBrowser
from conatus_browser.browser.simple import SimpleBrowser


def test_package_imports() -> None:
    """The installed package imports under its canonical name."""
    assert conatus_browser.__name__ == "conatus_browser"


def test_key_public_symbols() -> None:
    """Key public symbols exist and have the expected shape."""
    assert isinstance(BrowserConfig, type)
    assert isinstance(SimpleBrowser, type)
    assert isinstance(FullBrowser, type)
