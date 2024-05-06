"""# Action Parameters Handlers

This module contains the classes and functions to handle the parameters of an
`Action`:

- `ActionParam`: The class to define the parameters of an `Action`.
- `ActionIn`: The class to define the input parameters of an `Action`.
- `ActionOut`: The class to define the output parameters of an `Action`.
"""  # noqa: D415

import logging
from typing import Any

from pydantic import BaseModel, field_validator

from conatus.utils.errors import ActionParamValidationError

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
    required: bool = True
    implicit: bool = False
    description: str = ""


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

    inputs: list[ActionParam] = []
    _check_params_distinct = field_validator("inputs")(check_params_distinct)
    values: dict[str, Any] = {}

    def __init__(self, *args: ActionParam | list[ActionParam]) -> None:
        """Initialize the ActionIn class.

        You can pass a single `ActionParam` object or a list of `ActionParam`
        objects. That way, you don't have to think about it.

        Args:
            args: A single `ActionParam` object or a list of `ActionParam`
                objects. No two `ActionParam` objects can have the same name.
        """
        args_is_list = bool(args and isinstance(args[0], list))
        new_args = args[0] if args_is_list else args
        super().__init__(inputs=new_args)

    def _validate_positional_args(
        self, positional_args: list[Any]
    ) -> dict[str, Any]:
        """Validate the positional arguments of an Action.

        Args:
            positional_args: The positional arguments to the action.

        Returns:
            The validated inputs so far, as well as potential error messages.

        Raises:
            ActionParamValidationError: If the inputs are invalid.
        """
        values: dict[str, Any] = {}
        if len(positional_args) == 0 or positional_args[0] == []:
            return values
        if len(positional_args) > len(self.inputs):
            msg = "Too many positional arguments. There are too few parameters."
            logger.error(msg)
            raise ActionParamValidationError(msg)
        for arg_i, arg in enumerate(positional_args):
            # We let the charade go on until we reach the limit of the inputs
            if len(values) >= len(self.inputs):
                break
            if not isinstance(arg, self.inputs[arg_i].type):
                msg = (
                    f"Parameter {self.inputs[arg_i].name} must be of "
                    f"type {self.inputs[arg_i].type}."
                )
                logger.error(msg)
                raise ActionParamValidationError(msg)
            values[self.inputs[arg_i].name] = arg
        return values

    def _validate(
        self,
        positional_args: list[Any] = [],  # noqa: B006
        keyword_args: dict[str, Any] = {},  # noqa: B006
    ) -> dict[str, Any]:
        """Validate the inputs parameters of an Action.

        It takes arbitrary inputs in the form of the dictionary of keyword
        arguments and the list of positional arguments. It validates
        them against the parameters of the Action. It does NOT modify the
        Action object itself. That way, you can call `validate_inputs()` to
        check existing `self.values`, and `add_inputs()` can call this
        method to validate new inputs.

        This method checks that:
            1. the positional arguments match the required parameters
            (name + type)
            2. all required parameters are present
            3. that the types are correct
            4. no extra parameters are present

        Args:
            keyword_args: The inputs to the action.
            positional_args: The positional arguments to the action.

        Returns:
            The validated inputs.

        Raises:
            ActionParamValidationError: If the inputs are invalid.
        """
        values = self._validate_positional_args(positional_args)
        for param in self.inputs:
            logger.debug(param)
            logger.debug(values)
            if param.name in values and param.name in keyword_args:
                msg = f"Parameter {param.name} is defined twice."
                logger.error(msg)
                raise ActionParamValidationError(msg)
            if param.name in values:
                continue
            if param.name not in keyword_args:
                if param.required:
                    msg = f"Missing required parameter: {param.name}"
                    logger.error(msg)
                    raise ActionParamValidationError(msg)
                if not param.implicit:
                    values[param.name] = None
            else:
                if not isinstance(keyword_args[param.name], param.type):
                    msg = (
                        f"Parameter {param.name} must be of type {param.type}."
                    )
                    logger.error(msg)
                    raise ActionParamValidationError(msg)
                    continue
                values[param.name] = keyword_args[param.name]
        extra_params = set(keyword_args.keys()) - {
            param.name for param in self.inputs
        }
        if extra_params:
            msg = f"Extra parameters: {extra_params}"
            logger.error(msg)
            raise ActionParamValidationError(msg)
        return values

    def validate_inputs(self) -> None:
        """Validate the inputs.

        The validation heavy-lifing is done in the private `_validate` method.
        This method is just a wrapper around it.
        """
        self._validate([], self.values)

    def add_inputs(
        self,
        *args: Any,  # noqa: ANN401
        **kwargs: Any,  # noqa: ANN401
    ) -> None:
        """Add the inputs for the action and validate them.

        The validation heavy-lifing is done in the private `_validate` method.

        Args:
            args: The positional arguments to the action.
            kwargs: The inputs to the action.
        """
        logger.debug(f"Adding inputs: {args}, {kwargs}")
        self.values = self._validate(list(args), kwargs)


class ActionOut(BaseModel):
    """Action output class."""

    outputs: list[ActionParam] = []
    _check_params_distinct = field_validator("outputs")(check_params_distinct)

    def __init__(self, *args: ActionParam | list[ActionParam]) -> None:
        """Initialize the ActionOut class.

        You can pass a single `ActionParam` object or a list of `ActionParam`
        objects. That way, you don't have to think about it.

        Args:
            args: A single `ActionParam` object or a list of `ActionParam`
                objects. No two `ActionParam` objects can have the same name.
        """
        args_is_list = bool(args and isinstance(args[0], list))
        new_args = args[0] if args_is_list else args
        super().__init__(outputs=new_args)
