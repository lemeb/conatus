"""`Action` class."""

from typing import (  # noqa: UP035
    Callable,
    ParamSpec,
    TypeVar,
)

# ParamSpec for the `TypedAction` class that represents the input parameters
# of an action function.
P = ParamSpec("P")
# TypeVar for the return type of an action function.
R = TypeVar("R")


def _action_function(func: Callable[P, R]) -> Callable[P, R]:
    """Internal function to mark a method as an action function.

    Yes, this is a hack and it makes type-checkers unhappy. Unfortunately,
    cleaner solutions (such as creating a new class or Protocol) were not
    able to propagate the types of the function properly to the aforementioned
    type-checkers.

    Args:
        func: The function that the action will call.

    Returns:
        The same function that was passed as an argument.
    """
    func.__is_action_function = True  # type: ignore[attr-defined] # pyright: ignore[reportFunctionMemberAccess] # noqa: SLF001
    return func
