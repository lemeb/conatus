"""Module related to the `task` decorator."""

from collections.abc import Callable, Sequence
from typing import (
    cast,
    overload,
)

from conatus._types import FunctionType
from conatus.actions.action import (
    Action,
    ActionBlueprint,
)
from conatus.actions.starter_packs import ActionStarterPack
from conatus.actions.utils.schema_extraction import extract_function_info
from conatus.tasks.base import BaseTask, Ps, R
from conatus.tasks.default import Task

type RawAction = Action | ActionBlueprint | ActionStarterPack | FunctionType
"""A raw action that can be converted to an action."""


@overload
def task() -> Callable[[Callable[Ps, R]], BaseTask[R, Ps]]: ...


@overload
def task(fn: Callable[Ps, R], /) -> BaseTask[R, Ps]: ...


@overload
def task(
    *,
    extend: type[BaseTask[R, Ps]] | None = None,
    actions: Sequence[Action | ActionBlueprint]
    | ActionStarterPack
    | None = None,
) -> Callable[[Callable[Ps, R]], BaseTask[R, Ps]]: ...


@overload
def task(
    fn: Callable[Ps, R],
    /,
    extend: type[BaseTask[R, Ps]] | None = None,
    actions: Sequence[Action | ActionBlueprint]
    | ActionStarterPack
    | None = None,
) -> BaseTask[R, Ps]: ...


def task(
    fn: Callable[Ps, R] | None = None,
    /,
    extend: type[BaseTask[R, Ps]] | None = None,
    actions: Sequence[Action | ActionBlueprint]
    | ActionStarterPack
    | None = None,
) -> BaseTask[R, Ps] | Callable[[Callable[Ps, R]], BaseTask[R, Ps]]:
    """Create a [`Task`][conatus.tasks.default.Task] from a function.

    Args:
        fn: The function to wrap in a task.
        actions: The actions to add to the task.
        extend: The task to extend.

    Returns:
        The [`BaseTask`][conatus.tasks.base.BaseTask] or a callable that returns
        a [`BaseTask`][conatus.tasks.base.BaseTask]. Note that a
        [`BaseTask`][conatus.tasks.base.BaseTask] will never actually be
        returned, since it's an abstract class; a subclass of
        [`BaseTask`][conatus.tasks.base.BaseTask] will always be returned.
    """
    if not extend:
        extend = Task

    def wrapper(fn: Callable[Ps, R]) -> BaseTask[R, Ps]:
        function_info = extract_function_info(fn)
        outputs = (
            cast("R", function_info.returns.type_hint)
            if not isinstance(function_info.returns, list)
            else [return_.type_hint for return_ in function_info.returns]
        )
        inputs = {
            param_name: param_info.type_hint
            for param_name, param_info in function_info.parameters.items()
        }
        description_part2 = (
            " -- " + function_info.description
            if function_info.description
            else ""
        )
        description = f"{fn.__name__}{description_part2}"
        return extend(
            description=description,
            actions=actions,
            inputs=inputs,
            outputs=outputs,
        )

    if fn is None:
        return wrapper
    return wrapper(fn)
