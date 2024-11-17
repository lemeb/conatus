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
        type_: The type of the parameter. (We use `type_` to disambiguate
            from Python's built-in `type`.)
        required: Whether the parameter is required or not.
        implicit: Whether the parameter will be hidden from view
            to the end user or AI agents.
        description: A description of the parameter.
    """

    name: str
    type_: type
    required: bool = True
    implicit: bool = False
    description: str = ""


def check_params_distinct(params: list[ActionParam]) -> list[ActionParam]:
    """Check that the ActionParam given by the user are distinct.

    Raises:
        ValueError: if the parameters don't have distinct names.

    Returns:
        A list of the action parameters
    """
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
            if not isinstance(arg, self.inputs[arg_i].type_):
                msg = (
                    f"Parameter {self.inputs[arg_i].name} must be of "
                    f"type {self.inputs[arg_i].type_}."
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
                if not isinstance(keyword_args[param.name], param.type_):
                    msg = (
                        f"Parameter {param.name} must be of type {param.type_}."
                    )
                    logger.error(msg)
                    raise ActionParamValidationError(msg)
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

        The validation heavy-lifting is done in the private `_validate` method.
        This method is just a wrapper around it.
        """
        self._validate([], self.values)

    def add_inputs(
        self,
        *args: Any,  # noqa: ANN401
        **kwargs: Any,  # noqa: ANN401
    ) -> None:
        """Add the inputs for the action and validate them.

        The validation heavy-lifting is done in the private `_validate` method.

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
    values: dict[str, Any] = {}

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

    def _validate_results_types(
        self,
        expected_types_in_order: list[type],
        inferred_types_in_order: list[type],
    ) -> None:
        """Validates types (incl. unions) of results.

        Args:
            expected_types_in_order: The expected types of the results.
            inferred_types_in_order: The inferred types of the results.

        Raises:
            ActionParamValidationError: If the types of the results are invalid.
        """
        for i, (expected_type, inferred_type) in enumerate(
            zip(expected_types_in_order, inferred_types_in_order, strict=True)
        ):
            if not issubclass(inferred_type, expected_type):
                msg = (
                    f"Given the results provided, we assumed the following:"
                    f" {expected_types_in_order}. This corresponds "
                    f"to the following arguments: {self.outputs}."
                    f"However, we got: {inferred_types_in_order}."
                )
                msg += (
                    f"Parameter {self.outputs[i].name} must be of type "
                    f"{expected_type}."
                )
                logger.error(msg)
                raise ActionParamValidationError(msg)

    def validate_results(self, res: Any) -> None:  # noqa: ANN401
        """Validate the results of the action.

        It will check that:

        1. The results are of the correct type.
        2. All required parameters are present.
        3. No extra parameters are present.

        The validation logic is as follows:

        * **If the object is a singleton**: We check that there's only one
            output parameter, and that the result is of the correct type.
        * **If the object is a dictionary**:
            * _If the expected outputs are only one dictionary_: We treat the
            dictionary as a singleton.
            * _If the expected outputs are a list_: We check that all required
            parameters are present, and that no extra parameters are present.
            We also check that the types are correct.
        * **If the object is a list or a tuple**:
            * _Id the expected outputs are only one list object_: We treat the
            list as a singleton.
            * _If the expected outputs are a list_: We check that all required
            parameters are present, and that no extra parameters are present.
            We also check that the types are correct. For simplicity reasons,
            we only allow the list to have the exact type order as the
            `outputs`. This might change in the future.

        Raises:
            ActionParamValidationError: if the number of outputs is different
                from the number of expected outputs.
        """
        expected_types_in_order: list[type] = [
            param.type_ for param in self.outputs
        ]
        inferred_types_in_order: list[type] = [type(res)]
        if isinstance(res, dict) and len(self.outputs) > 1:
            inferred_types_in_order = []
            # We check that all the values in res match all the values in
            # self.outputs, and then order them in the same way.
            for param in self.outputs:
                if param.name not in res:
                    msg = f"Missing required parameter: {param.name}"
                    logger.error(msg)
                    raise ActionParamValidationError(msg)
                inferred_types_in_order.append(type(res[param.name]))
        elif isinstance(res, list | tuple) and len(self.outputs) > 1:
            inferred_types_in_order = []
            # We check that all the values in res match all the values in
            # self.outputs, and then order them in the same way.
            if len(res) != len(self.outputs):
                msg = "The number of outputs is different from the number of"
                msg += " expected outputs."
                logger.error(msg)
                raise ActionParamValidationError(msg)
            for i, _ in enumerate(self.outputs):
                inferred_types_in_order.append(type(res[i]))
        self._validate_results_types(
            expected_types_in_order, inferred_types_in_order
        )

    def pack_all_results(self, res: Any) -> "ActionOut":  # noqa: ANN401
        """Pack the outputs of the action.

        This performs validation in the background. Check `validate_results()`
        for more information.

        Args:
            res: The output (s) of the action.

        Returns:
            The packed outputs.
        """
        self.validate_results(res)
        self.values = res
        return self

    def unpack_results(self) -> tuple[Any]:
        """Unpack the results of the action.

        Returns the results of the action as a tuple, so it can be unpacked,
        in the order of the `ActionParam` objects in the `outputs` attribute.

        Returns:
            The unpacked results.
        """
        return tuple(self.values[val.name] for val in self.outputs)
