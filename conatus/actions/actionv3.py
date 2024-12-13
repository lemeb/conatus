"""`Action` class."""

from typing import (  # noqa: UP035
    Callable,
    ParamSpec,
    TypeVar,
    overload,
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


@overload
def action_function() -> Callable[[Callable[P, R]], Callable[P, R]]: ...


@overload
def action_function(
    func: None,
) -> Callable[[Callable[P, R]], Callable[P, R]]: ...


@overload
def action_function(func: Callable[P, R]) -> Callable[P, R]: ...


def action_function(
    func: Callable[P, R] | None = None,
) -> Callable[P, R] | Callable[[Callable[P, R]], Callable[P, R]]:
    """Decorator to specify an action function within an `Action` subclass.

    This method is not meant to be called directly. This only adds a bit of
    metadata to the function so that the class can later find it and properly
    execute it.

    One of the effects of this decorator is that it will essentially ensure
    that the `self` argument is removed from the schema we build out of the
    signature and docstring of the function. This is fine 99.9% of the
    times, but if you have defined a static method whose first argument is
    somehow named `self`, you are going to get unexpected behavior.

    Args:
        func: The function that the action will call.

    Returns:
        The same function that was passed as an argument.
    """
    # NOTE: If we end up allowing users to pass arguments to this decorator,
    # we'll have to use a wrapper function here.
    if func is None:
        return _action_function
    return _action_function(func)


class ActionFunctionNotFoundError(Exception):
    """Error raised when no action function was found in a class."""

    def __init__(self, class_name: str) -> None:
        """Initialize the exception.

        Args:
            class_name: Name of the class where no action function was found.
        """
        super().__init__(f"No action function found in class {class_name}")


class MultipleActionFunctionsError(Exception):
    """Error raised when multiple action functions were found in a class."""

    def __init__(self, class_name: str) -> None:
        """Initialize the exception.

        Args:
            class_name: Name of the class where multiple action functions
                were found.
        """
        super().__init__(
            f"Multiple action functions found in class {class_name}"
        )
