"""Utilities for parsing callables (core/tasks assembly layer)."""

from conatus.actions.parsing.actions import add_termination_action

from .callable_parsing import parse_callable_for_task
from .definition import init_definition_decorated, init_definition_not_decorated
from .parse_inputs import get_inputs_with_positions, process_inputs_outputs

__all__ = [
    "add_termination_action",
    "get_inputs_with_positions",
    "init_definition_decorated",
    "init_definition_not_decorated",
    "parse_callable_for_task",
    "process_inputs_outputs",
]
