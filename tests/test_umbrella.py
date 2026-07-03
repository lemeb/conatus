"""Tests for the ``conatus`` umbrella package's lazy top-level re-exports.

The umbrella recovers the pre-split public API (``from conatus import Task``,
...) via a PEP 562 module ``__getattr__`` so that ``import conatus`` never
eagerly drags in heavy member stacks (Playwright et al.). These tests pin
both properties: every re-exported name is the *same object* as the member's,
and a bare ``import conatus`` stays light.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from typing import cast

import pytest

import conatus

#: Every public umbrella name -> its member home ``(module, attribute)``.
#: Kept as an independent copy (not read from ``conatus._LAZY_ATTRS``) so a
#: mapping regression in the umbrella cannot silently rewrite the test.
EXPECTED_EXPORTS: dict[str, tuple[str, str]] = {
    "AIPrompt": ("conatus_llm.inputs_outputs.prompt", "AIPrompt"),
    "Action": ("toolslurp.action", "Action"),
    "Agent": ("conatus_core.agents.base", "Agent"),
    "Browser": ("conatus_browser.browser", "Browser"),
    "Task": ("conatus_core.tasks.default", "Task"),
    "UserAIMessage": ("conatus_llm.inputs_outputs.messages", "UserAIMessage"),
    "action": ("toolslurp.decorators", "action"),
    "browsing_actions": ("conatus_actions.starter_packs", "browsing_actions"),
    "task": ("conatus_core.tasks.decorator", "task"),
    "visible_browsing_actions": (
        "conatus_actions.starter_packs",
        "visible_browsing_actions",
    ),
}


def test_all_matches_expected_exports() -> None:
    """``conatus.__all__`` is exactly the pre-split top-level API."""
    assert sorted(conatus.__all__) == sorted(EXPECTED_EXPORTS)


def test_reexports_are_the_member_objects() -> None:
    """Each ``__all__`` name resolves to the member's very object."""
    for name, (module_name, attribute) in EXPECTED_EXPORTS.items():
        umbrella_object: object = cast("object", getattr(conatus, name))
        member_object: object = cast(
            "object", getattr(importlib.import_module(module_name), attribute)
        )
        assert umbrella_object is member_object, (
            f"conatus.{name} is not {module_name}.{attribute}"
        )


def test_dir_includes_lazy_names() -> None:
    """``dir(conatus)`` advertises the lazy re-exports."""
    listing = dir(conatus)
    for name in EXPECTED_EXPORTS:
        assert name in listing


def test_unknown_attribute_raises_attribute_error() -> None:
    """Unknown names still raise ``AttributeError``, per PEP 562."""
    missing_name = "does_not_exist"
    with pytest.raises(AttributeError, match=missing_name):
        getattr(conatus, missing_name)


def test_import_conatus_is_lazy() -> None:
    """A bare ``import conatus`` must not pull in browser/playwright stacks.

    Runs in a fresh subprocess so this test is immune to whatever the current
    pytest process has already imported.
    """
    program = (
        "import sys\n"
        "import conatus\n"
        "heavy = [m for m in sys.modules\n"
        "         if m == 'playwright' or m.startswith('playwright.')\n"
        "         or m == 'conatus_browser'\n"
        "         or m.startswith('conatus_browser.')]\n"
        "assert not heavy, f'eagerly imported: {heavy}'\n"
    )
    _ = subprocess.run(  # noqa: S603
        [sys.executable, "-c", program],
        check=True,
    )
