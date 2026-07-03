"""Import smoke tests for conatus_actions.

Member CI runs these against the INSTALLED wheel (fresh venv, not the
workspace checkout), so keep them dependency-light: they guard that the
wheel installs and imports standalone. The full cross-member test suite
lives in the ROOT `tests/` and is root CI's job.
"""

from __future__ import annotations

import conatus_actions
from conatus_actions.standard_actions import Print, Terminate, print_to_console


def test_package_imports() -> None:
    """The installed package imports under its canonical name."""
    assert conatus_actions.__name__ == "conatus_actions"


def test_key_public_symbols() -> None:
    """Key public symbols exist and have the expected shape."""
    assert isinstance(Print, type)
    assert isinstance(Terminate, type)
    assert callable(print_to_console)
