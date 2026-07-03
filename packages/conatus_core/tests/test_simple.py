"""Import smoke tests for conatus_core.

Member CI runs these against the INSTALLED wheel (fresh venv, not the
workspace checkout), so keep them dependency-light: they guard that the
wheel installs and imports standalone. The full cross-member test suite
lives in the ROOT `tests/` and is root CI's job.

Provider SDKs are extras-only on conatus_llm, so nothing here may assume
`openai` (or any other provider client) is installed. No agent is run.
"""

from __future__ import annotations

import conatus_core
from conatus_core.agents.base import Agent, BaseAgent
from conatus_core.tasks.base import BaseTask


def test_package_imports() -> None:
    """The installed package imports under its canonical name."""
    assert conatus_core.__name__ == "conatus_core"


def test_key_public_symbols() -> None:
    """Key public symbols exist and have the expected shape."""
    assert isinstance(BaseTask, type)
    assert isinstance(BaseAgent, type)
    assert issubclass(Agent, BaseAgent)
