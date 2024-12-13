"""`Action` class."""

from typing import (  # noqa: UP035
    Any,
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


class ActionBlueprint(type):
    """Metaclass for the `Action` base classes.

    This metaclass will be called whenever an `Action` class (not an instance)
    will be defined. Note that this will be called even for subclasses at
    class creation time. (At class instantiation type, it's `Action.__new__`
    that should be called.)
    """

    # NOTE: This function does not check for the presence of the
    # `__is_action_function` in attributes of the base classes of the action
    # method. (This is different from the MRO, by the way: base classes are
    # just the classes that are passed as parameters when creating the
    # class.) This could be implemented later if need be, since we
    # obviously have access to the bases in `ActionBlueprint.__new__`.

    @staticmethod
    def identify_action_function(
        name: str,
        namespace: dict[str, Any],  # pyright: ignore[reportExplicitAny]
    ) -> Callable[..., Any]:  # pyright: ignore[reportExplicitAny]
        """Identify the action function in the class namespace.

        We use the `__is_action_function` attribute to identify the action
        function. This attribute is added by the `@action_function` decorator.

        Unfortunately, there's no easy way to implement this logic in the
        `@action_function` decorator, since we're dealing at this stage with
        classes that haven't been fully created. So we have to wait until
        we are in the metaclass to do this check.

        Args:
            name: The class name. It can't be retrieved from namespace.
            namespace: The class namespace

        Returns:
            The action function.

        Raises:
            ActionFunctionNotFoundError: If no action function was found in the
                class namespace.
            MultipleActionFunctionsError: If multiple action functions were
                found in the class namespace.
        """
        executable: Callable[..., Any] | None = None  # pyright: ignore[reportExplicitAny]

        for value in namespace.values():  # pyright: ignore[reportAny]
            if hasattr(value, "__is_action_function"):  # pyright: ignore[reportAny]
                if executable is not None:
                    raise MultipleActionFunctionsError(name)
                executable = value

        if executable is None:
            raise ActionFunctionNotFoundError(name)

        return executable

    @staticmethod
    def detect_action_function_in_bases(bases: tuple[type, ...]) -> bool:
        """Check if an action function is present in the base classes.

        To be clear, the check is very crude: we just look for the presence
        of the `_action_function` attribute in the base classes.

        Args:
            bases: Base classes of the class being created. Does not need
                to be only `Action` subclasses.

        Returns:
            True if an action function is found in the base classes, False
                otherwise.
        """
        return any(hasattr(base, "_action_function") for base in bases)
