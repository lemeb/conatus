"""Action class."""

from pydantic import BaseModel

from conatus.actions.param import ActionParam


class Action(BaseModel):
    """Base Action class.

    This class is not meant to be used alone, but rather to be inherited by
    other `Action` classes.

    An `Action` is essentially a wrapper around its `.execute()` method. Most
    run times (ARL or LLM) will not see the `Action` object, but rather
    something more akin to a function call.

    A subclass of `Action` should implement the `.execute()` method, which
    will be called by the run time.

    Attributes:
        pythonic_name (str): The name of the action in Pythonic form.
        inputs (list[ActionParam]): The inputs to the action.
        outputs (list[ActionParam]): The outputs of the action.
    """

    pythonic_name: str
    inputs: list[ActionParam]
    outputs: list[ActionParam]
