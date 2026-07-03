"""Import smoke tests for conatus_llm.

Member CI runs these against the INSTALLED wheel (fresh venv, not the
workspace checkout), so keep them dependency-light: they guard that the
wheel installs and imports standalone. The full cross-member test suite
lives in the ROOT `tests/` and is root CI's job.

Provider SDKs are extras-only (MIGRATION_PLAN section 7), so nothing here
may assume `openai` / `anthropic` / `google-genai` are installed.
"""

from __future__ import annotations

import conatus_llm
from conatus_llm.inputs_outputs.messages import UserAIMessage
from conatus_llm.inputs_outputs.prompt import AIPrompt


def test_package_imports() -> None:
    """The installed package imports under its canonical name."""
    assert conatus_llm.__name__ == "conatus_llm"


def test_key_public_symbols() -> None:
    """The base (extras-free) public API is re-exported at the top level."""
    assert conatus_llm.AIPrompt is AIPrompt
    assert conatus_llm.UserAIMessage is UserAIMessage
    assert "AIPrompt" in conatus_llm.__all__
    assert "UserAIMessage" in conatus_llm.__all__
