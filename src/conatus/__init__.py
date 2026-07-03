"""Conatus umbrella package.

Re-exports the pre-split top-level public API from the workspace members.
The re-exports are **lazy** (PEP 562 module ``__getattr__``) so that
``import conatus`` stays light: heavy member stacks (e.g. the Playwright
browser layer) are only imported when the corresponding attribute is first
accessed.

Only the top-level names below are shimmed. Deep pre-split paths (e.g.
``conatus.utils.browser.*``, ``conatus.models.*``) are intentionally NOT
shimmed -- import the member packages (``conatus_browser``, ``conatus_llm``,
...) directly instead.
"""

from importlib import import_module
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from conatus_actions.starter_packs import (
        browsing_actions,
        visible_browsing_actions,
    )
    from conatus_browser.browser import Browser
    from conatus_core.agents.base import Agent
    from conatus_core.tasks.decorator import task
    from conatus_core.tasks.default import Task
    from conatus_llm.inputs_outputs.messages import UserAIMessage
    from conatus_llm.inputs_outputs.prompt import AIPrompt
    from toolslurp.action import Action
    from toolslurp.decorators import action

__all__ = [
    "AIPrompt",
    "Action",
    "Agent",
    "Browser",
    "Task",
    "UserAIMessage",
    "action",
    "browsing_actions",
    "task",
    "visible_browsing_actions",
]

#: Maps each lazily re-exported name to ``(member module, attribute)``.
_LAZY_ATTRS: dict[str, tuple[str, str]] = {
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


def __getattr__(name: str) -> object:
    """Resolve a public name from its member package on first access.

    The resolved object is cached in the module namespace, so the member
    import only runs once per name.

    Returns:
        The object re-exported under ``name``.

    Raises:
        AttributeError: If ``name`` is not part of the public API.
    """
    try:
        module_name, attribute = _LAZY_ATTRS[name]
    except KeyError:
        message = f"module {__name__!r} has no attribute {name!r}"
        raise AttributeError(message) from None
    value = cast("object", getattr(import_module(module_name), attribute))
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    """List module attributes, including the lazy re-exports.

    Returns:
        The sorted union of the real module namespace and ``__all__``.
    """
    return sorted(set(globals()) | set(__all__))
