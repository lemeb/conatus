"""ActionParam class."""

from pydantic import BaseModel


class ActionParam(BaseModel):
    """Action parameter class.

    This class is used to define the parameters of an `Action`. An `Action`
    will have a list of `ActionParam` objects in its `inputs` and `outputs`
    attributes.

    This is a way of enforcing strong typing in the `Action` classes. We're
    implementing a new programming language here!

    Attributes:
        name: The name of the parameter.
        type: The type of the parameter.
        required: Whether the parameter is required or not.
        implicit: Whether the parameter will be hidden from view
            to the end user or AI agents.
        description: A description of the parameter.
    """

    name: str
    type: type
    required: bool
    implicit: bool
    description: str
