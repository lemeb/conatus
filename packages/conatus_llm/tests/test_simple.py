"""Import smoke tests for conatus_llm.

Member CI runs these against the INSTALLED wheel (fresh venv, not the
workspace checkout), so keep them dependency-light: they guard that the
wheel installs and imports standalone. The full cross-member test suite
lives in the ROOT `tests/` and is root CI's job.
"""

from __future__ import annotations

import conatus_llm


def test_package_imports() -> None:
    """The installed package imports under its canonical name."""
    assert conatus_llm.__name__ == "conatus_llm"
