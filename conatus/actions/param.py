"""# Action Parameters Handlers

This module contains the classes and functions to handle the parameters of an
`Action`:

- `ActionParam`: The class to define the parameters of an `Action`.
- `ActionIn`: The class to define the input parameters of an `Action`.
- `ActionOut`: The class to define the output parameters of an `Action`.
"""  # noqa: D415

import logging

from pydantic import BaseModel, field_validator

logger = logging.getLogger("conatus")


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


def check_params_distinct(params: list[ActionParam]) -> list[ActionParam]:
    """Check that the ActionParam given by the user are distinct."""
    names = [param.name for param in params]
    if len(names) != len(set(names)):
        msg = f"The parameters must have distinct names: {names}"
        logger.error(msg)
        raise ValueError(msg)
    return params


class ActionIn(BaseModel):
    """Action input class."""

    inputs: list[ActionParam]
    _check_params_distinct = field_validator("inputs")(check_params_distinct)

    def __init__(self, *args: ActionParam | list[ActionParam]) -> None:
        """Initialize the ActionIn class.

        You can pass a single `ActionParam` object or a list of `ActionParam`
        objects. That way, you don't have to think about it.

        Args:
            args: A single `ActionParam` object or a list of `ActionParam`
                objects. No two `ActionParam` objects can have the same name.
        """
        new_args = args[0] if isinstance(args[0], list) else args
        super().__init__(inputs=new_args)


class ActionOut(BaseModel):
    """Action output class."""

    outputs: list[ActionParam]
    _check_params_distinct = field_validator("outputs")(check_params_distinct)

    def __init__(self, *args: ActionParam | list[ActionParam]) -> None:
        """Initialize the ActionOut class.

        You can pass a single `ActionParam` object or a list of `ActionParam`
        objects. That way, you don't have to think about it.

        Args:
            args: A single `ActionParam` object or a list of `ActionParam`
                objects. No two `ActionParam` objects can have the same name.
        """
        new_args = args[0] if isinstance(args[0], list) else args
        super().__init__(outputs=new_args)
