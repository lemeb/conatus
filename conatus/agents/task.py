"""Representation of a task for an agent."""

from collections import OrderedDict
from dataclasses import dataclass

from conatus.actions.utils.type_hint_handling import TypeOfType


@dataclass
class AgentTask:
    """The task of the agent."""

    user_prompt: str
    """The task to perform."""

    expected_output: OrderedDict[str, TypeOfType]
    """The expected output of the task."""
