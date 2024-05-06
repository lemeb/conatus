"""Action class."""

from typing import Any

from pydantic import BaseModel

from conatus.actions.param import ActionIn, ActionOut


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

    def execute_wrapper(
        self,
        args: Any,  # noqa: ANN401
        **kwargs: dict[str, Any],
    ) -> ActionOut:
        """Wrapper around the execute method.

        This method is called by the run time. It 'sees' the action as a pure
        function, with keyword arguments.

        The method calls the `.setup()` method, and then the
        `.execute()` method.

        We allow for the action to be called with positional arguments.

        Args:
            args: The arguments to the action.
            kwargs: The arguments to the action.

        Returns:
            The outputs of the action.
        """
        self.inputs.add_inputs(args, kwargs)
        return self.setup().execute(self.inputs)

    def execute(self, inputs: ActionIn) -> ActionOut:
        """Execute the action.

        This method should be implemented by the subclass. It will be called
        by the run time.

        Some notes on the execute method:

        - The inputs to the action are passed in as an `ActionIn` object.
        You can assume that the inputs are valid. If you're paranoid, you
        can check the inputs' validity using the `ActionIn` object's
        `validate_inputs()` method.

        Args:
            inputs: The inputs to the action.

        Returns:
            The outputs of the action.
        """
        raise NotImplementedError
