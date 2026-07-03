"""Assemble the definition of a task."""

from __future__ import annotations

import sys
from collections import OrderedDict
from typing import TYPE_CHECKING, Any

from conatus_common._types import TypeOfType
from conatus_common.common_constants import DEFAULT_MAX_RESULT_REPR_LEN

from conatus_core.parsing.actions import add_termination_action
from conatus_core.tasks.callable_parsing.parse_inputs import (
    process_inputs_outputs,
)
from conatus_core.tasks.definition import TaskDefinition

if TYPE_CHECKING:
    from conatus_common._types import ParamType
    from toolslurp.action import Action
    from toolslurp.utils.function_info_types import ParamKind

# TypeVar(..., default=...) is only available in Python 3.13 and later.
if sys.version_info >= (3, 13):
    pass  # pyright: ignore[reportUnreachable]
else:  # pragma: no cover
    pass

TypeCollection = dict[str, TypeOfType] | list[TypeOfType]
"""Type alias representing a dictionary or list of type hints."""


def init_definition_not_decorated(
    *,
    name: str,
    description: str,
    all_actions: list[Action],
    inputs: TypeCollection | TypeOfType | None,
    outputs: TypeCollection | TypeOfType | None,
    starting_variables: list[ParamType] | dict[str, ParamType] | None,
    user_provided_actions_keys: list[str],
    max_var_repr_len: int | None,
    flatten_output_to_string: bool = False,
) -> TaskDefinition:
    """Initialize the task definition if not processed via a decorator.

    Args:
        name: The name of the task.
        description: The description of the task.
        all_actions: The list of actions to add to the task.
        inputs: The inputs of the task.
        outputs: The outputs of the task.
        starting_variables: The starting variables of the task.
        user_provided_actions_keys: The keys of the user-provided actions.
        max_var_repr_len: The maximum length of the variable representation.
        flatten_output_to_string: Whether to flatten the output to a string.
            Will only be respected if `outputs` is `None`.

    Returns:
        The task definition.
    """
    if inputs is None and flatten_output_to_string:
        outputs = Any
    max_var_repr_len = max_var_repr_len or DEFAULT_MAX_RESULT_REPR_LEN
    processed_inputs_outputs = process_inputs_outputs(
        inputs=inputs,
        outputs=outputs,
        starting_variables=starting_variables,
        max_var_repr_len=max_var_repr_len,
    )
    all_actions = add_termination_action(
        existing_actions=all_actions,
        expected_outputs=processed_inputs_outputs["outputs_with_positions"],
    )
    return TaskDefinition(
        name=name,
        user_prompt=description,
        actions=OrderedDict({action.name: action for action in all_actions}),
        user_provided_actions_keys=user_provided_actions_keys,
        flatten_output_to_string=flatten_output_to_string,
        **processed_inputs_outputs,
    )


def init_definition_decorated(
    *,
    name: str,
    description: str,
    all_actions: list[Action],
    inputs: OrderedDict[str, tuple[TypeOfType, ParamKind, bool, str]],
    outputs: OrderedDict[str, tuple[TypeOfType, str]],
    user_provided_actions_keys: list[str],
) -> TaskDefinition:
    """Initialize the task definition if processed via a decorator.

    Args:
        name: The name of the task.
        description: The description of the task.
        all_actions: The list of actions to add to the task.
        inputs: The inputs of the task.
        outputs: The outputs of the task.
        user_provided_actions_keys: The keys of the user-provided actions.

    Returns:
        The task definition.
    """
    all_actions = add_termination_action(
        existing_actions=all_actions,
        expected_outputs=outputs,
    )
    return TaskDefinition(
        name=name,
        user_prompt=description,
        actions=OrderedDict({action.name: action for action in all_actions}),
        user_provided_actions_keys=user_provided_actions_keys,
        inputs_with_positions=inputs,
        inputs_form=None,
        inputs_are_predefined=False,
        predefined_inputs=None,
        outputs_with_positions=outputs,
        outputs_form=None,
    )
