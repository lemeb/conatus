"""Assemble the runtime of a task."""

from __future__ import annotations

from typing import TYPE_CHECKING, overload

from conatus_core.runtime.runtime import Runtime
from conatus_core.runtime.state import RuntimeState
from conatus_core.tasks.callable_parsing.parse_inputs import (
    extract_starting_variables,
)

if TYPE_CHECKING:
    from conatus_common._types import ParamType

    from conatus_core.tasks.base import BaseTask
    from conatus_core.tasks.config import ConsolidatedTaskConfig
    from conatus_core.tasks.definition import TaskDefinition


@overload
def generate_state_and_runtime(
    *,
    task: BaseTask[ParamType, ...],
    config: None = None,
    definition: None = None,
    args: list[ParamType] | None = None,
    **kwargs: ParamType,
) -> tuple[RuntimeState, Runtime]: ...


@overload
def generate_state_and_runtime(
    *,
    config: ConsolidatedTaskConfig,
    definition: TaskDefinition,
    task: None = None,
    args: list[ParamType] | None = None,
    **kwargs: ParamType,
) -> tuple[RuntimeState, Runtime]: ...


def generate_state_and_runtime(
    *,
    task: BaseTask[ParamType, ...] | None = None,
    config: ConsolidatedTaskConfig | None = None,
    definition: TaskDefinition | None = None,
    args: list[ParamType] | None = None,
    **kwargs: ParamType,
) -> tuple[RuntimeState, Runtime]:
    """Generate the state and runtime for the task.

    Args:
        task: The task to run.
        definition: The definition of the task.
        config: The configuration for the task.
        args: The arguments to pass to the task.
        **kwargs: The keyword arguments to pass to the task.

    Returns:
        The state and runtime for the task.

    Raises:
        ValueError: If task is None and both definition and config are None.
    """
    args = args or []
    if task is not None:
        definition = task.definition
        config = task.config
    elif definition is None or config is None:
        msg = "Either task or both definition and config must be provided."
        raise ValueError(msg)
    extracted_starting_variables = (
        extract_starting_variables(
            definition,
            config,
            *args,
            **kwargs,
        )
        if not definition.inputs_are_predefined
        or not definition.predefined_inputs
        else definition.predefined_inputs
    )
    state = RuntimeState(
        starting_variables=extracted_starting_variables,
        config=config,
    )
    runtime = Runtime(
        state=state,
        actions=definition.actions_list,
        config=config,
    )
    return state, runtime
