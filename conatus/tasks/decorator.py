"""Module related to the `task` decorator."""

from collections.abc import Callable, Sequence
from typing import (
    cast,
    overload,
)

from conatus._types import FunctionType, ParamType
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


# NOTE: I originally wanted to do this as a classmethod, which had the benefit
# of not needing to potentially specific specific classes of tasks to using
# or use on that function. The problem, as far as I can tell, is that:
# * on class / instance methods, you cannot mix-and-match generics. In other
#   words, the only thing allowed as a return type is not Self[R, Ps], but
#   rather just Self.
# * the classmethods don't seem to be valid constructors (even though they
#   return new instances.) This means that type checkers don't want to perform
#   inference of the instance based on the arguments of the classmethod. Here,
#   Ps and R are fixed through __init__ or the class definition, but through
#   this sort of class method back door, they are not.
# So we are left with this implementation (which is similar to the [`@action`]
# one): we have to have a decorator whose generic parameters are defined
# outside of the class definition. That's sort of the only way this can work.
# (Well, the decorator function as a classmethod works totally fine, but the
# type checkers loudly freak out.)
# Another alternative considered, which would have been even more ergonomic,
# was simply to hijack the `__call__` method of the `Task` class and its
# subclasses. But `__call__` is already use as a wrapper around `run`, and
# we really need this function to behave correctly with the generics related
# to the inputs / outputs of the task. Making `__call__` a two-headed hydra
# made it so that type-checkers would not properly infer generics when you
# wanted to use `__call__` to run the task, defeating the purpose of generics
# in the first place. But if a genius overloading construct could be devised,
# it would be the best solution. As far as I can tell, however, cramming
# two different `ParamSpec`s into the same function signature [1] is not
# possible.
# [1] the expected signature of `__call__` in this situation would be something
# like the following:
# self, fn: Callable[Ps2, R2] | None = None, *args: Ps.args, **kwargs: Ps.kwargs


@overload
def task() -> Callable[[Callable[Ps, R]], BaseTask[R, Ps]]: ...


@overload
def task(
    *,
    using: type[BaseTask[ParamType, ...]] = Task,
    actions: Sequence[Action | ActionBlueprint]
    | ActionStarterPack
    | None = None,
) -> Callable[[Callable[Ps, R]], BaseTask[R, Ps]]: ...


@overload
def task(fn: Callable[Ps, R], /) -> BaseTask[R, Ps]: ...


@overload
def task(
    fn: Callable[Ps, R],
    *,
    using: type[BaseTask[ParamType, ...]] = Task,
    actions: Sequence[Action | ActionBlueprint]
    | ActionStarterPack
    | None = None,
) -> BaseTask[R, Ps]: ...


def task(
    fn: Callable[Ps, R] | None = None,
    *,
    using: type[BaseTask[ParamType, ...]] = Task,
    actions: Sequence[Action | ActionBlueprint]
    | ActionStarterPack
    | None = None,
) -> BaseTask[R, Ps] | Callable[[Callable[Ps, R]], BaseTask[R, Ps]]:
    """Create a [`Task`][conatus.tasks.default.Task] from a function.

    Args:
        fn: The function to wrap in a task.
        actions: The actions to add to the task.
        using: If you want to mention a specific class of [`BaseTask`
            ][conatus.tasks.base.BaseTask] to use, you can do so here. Doing
            this will be equivalent to calling this class's constructor with
            the same arguments.

    Returns:
        The [`BaseTask`][conatus.tasks.base.BaseTask] or a callable that returns
        a [`BaseTask`][conatus.tasks.base.BaseTask]. Note that a
        [`BaseTask`][conatus.tasks.base.BaseTask] will never actually be
        returned, since it's an abstract class; a subclass of
        [`BaseTask`][conatus.tasks.base.BaseTask] will always be returned.
    """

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
        return cast(
            "BaseTask[R, Ps]",
            using(
                description=description,
                actions=actions,
                inputs=inputs,
                outputs=outputs,
            ),
        )

    if fn is None:
        return wrapper
    return wrapper(fn)
