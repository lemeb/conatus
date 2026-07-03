"""Import smoke tests for toolslurp.

Member CI runs these against the INSTALLED wheel (fresh venv, not the
workspace checkout), so keep them dependency-light: they guard that the
wheel installs and imports standalone. The full cross-member test suite
lives in the ROOT `tests/` and is root CI's job.
"""

from __future__ import annotations

import toolslurp
from toolslurp.action import Action
from toolslurp.decorators import action, convert_to_action


def test_package_imports() -> None:
    """The installed package imports under its canonical name."""
    assert toolslurp.__name__ == "toolslurp"


def test_key_public_symbols() -> None:
    """Key public symbols exist and have the expected shape."""
    assert isinstance(Action, type)
    assert callable(action)
    assert callable(convert_to_action)
