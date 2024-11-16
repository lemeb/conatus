"""Action class."""

import logging
from collections.abc import Callable
from typing import Any, get_type_hints, overload

from pydantic import BaseModel

from conatus.actions.param import ActionIn, ActionOut, ActionParam

logger = logging.getLogger("conatus")


class BaseAction(BaseModel):
    """Base action class. (We use `Action` as a synonym for `BaseAction`).

    This class is not meant to be used alone, but rather to be inherited by
    other `Action` classes.

    An `Action` is essentially a wrapper around its `.execute()` method. Most
    run times (ARL or LLM) will not see the `Action` object, but rather
    something more akin to a function call.

    A subclass of `Action` should implement the `.execute()` method, which
    will be called by the run time.

    Attributes:
        pythonic_name: The name of the action in Pythonic form.
        inputs: The inputs to the action.
        outputs: The outputs of the action.
    """

    pythonic_name: str
    inputs: ActionIn = ActionIn()
    outputs: ActionOut = ActionOut()

    def setup(self) -> "BaseAction":
        """Set up the action.

        The method should be implemented by the subclass, if need be. This
        method is called by the run time before the `.execute()` method.
        It can be used to set up the action before it is executed.

        You can assume that this method is called only once per `Action`
        instance. If an `Action` is called multiple times, a new instance
        might be created each time.

        There are no args. Any runtime that would make use of this action would
        not have the ability to pass in any arguments to this method.

        A 'proper' way to use this class, for instance, is to set up a
        connection to a database, using some of the class attributes.

        This method should return `self`. We use this pattern to allow for
        method chaining.

        Returns:
            The `Action` instance. (Please return `self`!)
        """
        return self

    def write_time_execute(
        self,
        *args: Any,  # noqa: ANN401
        **kwargs: dict[str, Any],
    ) -> ActionOut:
        """Execute the action at write time.

        This method is meant to be passed back to the `AIRunTime` context. That
        context will perform the job of unpacking `ActionOut` (with
        `StateUpdate` in particular).

        Args:
            args: The arguments to the action.
            kwargs: The arguments to the action.

        Returns:
            The outputs of the action.
        """
        return self.execute_wrapper(*args, **kwargs)

    def execute_time_execute(
        self,
        *args: Any,  # noqa: ANN401
        **kwargs: dict[str, Any],
    ) -> Any | tuple[Any]:  # noqa: ANN401
        """Execute the action at execute time.

        This method is meant to be called by the `ExecuteRunTime` context. It
        will not care for things like `StateUpdate`, so we just pass back
        the result.

        Args:
            args: The arguments to the action.
            kwargs: The arguments to the action.

        Returns:
            The result of the action. Tuple if multiple outputs, single value
            otherwise.
        """
        res = self.execute_wrapper(*args, **kwargs).unpack_results()
        if len(res) == 1:
            return res[0]
        return res

    def execute_wrapper(
        self,
        *args: Any,  # noqa: ANN401
        **kwargs: dict[str, Any],
    ) -> ActionOut:
        """Wrapper around the execute method.

        This method is common to both run times (write-time and execute-time).
        The write-time run time will need to get the full `ActionOut` passed
        back (so it can access `StateUpdate`), whereas the execute-time run
        time doesn't need it. `execute_wrapper` is the lowest common
        denominator.

        A few notes:

        * This method will populate the `ActionIn` object with the arguments
        passed in. It does not unpack `ActionOut` (see above.)
        * The method calls the `.setup()` method, and then the
        `.execute()` method. This might change.
        * We allow for the action to be called with positional arguments,
        although this is something we might want to reconsider.

        Args:
            args: The arguments to the action.
            kwargs: The arguments to the action.

        Returns:
            The outputs of the action.
        """
        self.inputs.add_inputs(*args, **kwargs)
        return self.setup().execute(self.inputs)

    def execute(self, inputs: ActionIn) -> ActionOut:
        """Execute the action.

        This method should be implemented by the subclass. It will be called
        by the run time.

        A few notes:

        * The inputs to the action are passed in as an `ActionIn` object.
        You can assume that the inputs are valid. If you're paranoid, you
        can check the inputs' validity using the `ActionIn` object's
        `validate_inputs()` method.

        Args:
            inputs: The inputs to the action.

        Returns:
            The outputs of the action.
        """
        _ = inputs  # Just to access the variable and suppress pyright's warning
        raise NotImplementedError


ExecuteWrapperType = Callable[..., ActionOut]
ArbitraryFunctionType = Callable[..., Any]


def generate_execute_wrapper(
    func: ArbitraryFunctionType, from_action: type = BaseAction
) -> ExecuteWrapperType:
    """Make an action from a function.

    This function takes a function and returns a `.execute_wrapper` function
    from a `BaseAction` class. The `.execute_wrapper` function will call the
    original function with the inputs passed in. The resulting `Action` will
    be the same as if it was defined manually.

    Args:
        func: The function to wrap.
        from_action: The class to inherit from. Default is `BaseAction`.

    Returns:
        The action that wraps the function.

    Raises:
        TypeError: If `from_action` is not a subclass of `BaseAction`.
    """
    # Fetch argument names and their types
    args_and_types = get_type_hints(func)

    # Check from_action is a subclass of BaseAction
    if not issubclass(from_action, BaseAction):
        msg = (
            f"from_action must be a subclass of BaseAction,"
            f"but you passed {from_action}."
        )
        logger.error(msg)
        raise TypeError(msg)

    # Define a new class dynamically inheriting from Action
    # mypy doesn't detect that from_action is a subclass of BaseAction
    class OnTheFlyAction(from_action):  # type: ignore[misc]
        # Store the inputs with their types
        pythonic_name: str = func.__name__
        inputs: ActionIn = ActionIn(
            [
                ActionParam(name=name, type_=type_)
                for name, type_ in args_and_types.items()
                if name != "return"
            ]
        )
        return_type: type | None = func.__annotations__["return"]
        if return_type is None:
            return_type = type(None)
        outputs: ActionOut = ActionOut(
            [ActionParam(name="result", type_=return_type)]
        )

        def execute(self, inputs: ActionIn) -> ActionOut:
            # Unpack inputs and call the original function
            res = func(**inputs.values)
            return self.outputs.pack_all_results(res)

    # Update the class name to reflect the function it wraps
    OnTheFlyAction.__name__ = f"{func.__name__}Action"

    # Return the class itself instead of an instance
    # Once again, mypy doesn't see that OnTheFlyAction is subclass of BaseAction
    return OnTheFlyAction().execute_wrapper  # type: ignore[no-any-return]


@overload
def make_action(func: ArbitraryFunctionType) -> ExecuteWrapperType: ...


@overload
def make_action(
    *, from_action: type[BaseAction] = BaseAction
) -> Callable[[ArbitraryFunctionType], ExecuteWrapperType]: ...


def make_action(
    func: Callable[..., ArbitraryFunctionType] | None = None,
    from_action: type[BaseAction] = BaseAction,
) -> Any:
    """Decorator to create an `Action.execute_wrapper` from a function.

    For example:

        ```python
        @make_action
        def my_function(param1: int, param2: str) -> float:
            return 3.14
        ```

    This can also be used with `from_action` to inherit from a custom action
    class:
        ```python
        class CustomAction(BaseAction):
            pythonic_name: str = "custom_action"
            inputs: ActionIn = ActionIn(
                [
                    ActionParam(name="a", type_=int),
                    ActionParam(name="b", type_=str),
                ]
            )
            outputs: ActionOut = ActionOut(
                [ActionParam(name="result", type_=str)]
            )
            def execute(self, inputs: ActionIn) -> ActionOut:
                return ActionOut(
                    [ActionParam(name="result", type_=str)]
                )
        @make_action(from_action=CustomAction)
        def test_action(a: int, b: str) -> str:
            return f"{a} {b}"
        ```

    Args:
        func: The function to wrap.
        from_action: The class to inherit from. Default is `BaseAction`.

    Returns:
        The `.execute_wrapper` method of `BaseAction` that wraps the function,
        or of the `from_action` class if specified.
    """

    def decorator(func: ArbitraryFunctionType) -> ExecuteWrapperType:
        return generate_execute_wrapper(func, from_action)

    if func is not None and callable(func):
        return decorator(func)
    return decorator
