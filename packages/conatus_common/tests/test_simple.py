"""Import smoke tests for conatus_common.

Member CI runs these against the INSTALLED wheel (fresh venv, not the
workspace checkout), so keep them dependency-light: they guard that the
wheel installs and imports standalone. The full cross-member test suite
lives in the ROOT `tests/` and is root CI's job.
"""

from __future__ import annotations

import conatus_common
from conatus_common.errors import MissingDependencyError
from conatus_common.logger import ConatusLogger
from conatus_common.run_async import run_async


def test_package_imports() -> None:
    """The installed package imports under its canonical name."""
    assert conatus_common.__name__ == "conatus_common"


def test_key_public_symbols() -> None:
    """Key public symbols exist and have the expected shape."""
    assert issubclass(MissingDependencyError, Exception)
    assert isinstance(ConatusLogger, type)
    assert callable(run_async)
