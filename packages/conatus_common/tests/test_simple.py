"""Import smoke tests for conatus_common.

Member CI runs these against the INSTALLED wheel (fresh venv, not the
workspace checkout), so keep them dependency-light: they guard that the
wheel installs and imports standalone. The full cross-member test suite
lives in the ROOT `tests/` and is root CI's job.
"""

from __future__ import annotations

import conatus_common


def test_package_imports() -> None:
    """The installed package imports under its canonical name."""
    assert conatus_common.__name__ == "conatus_common"
