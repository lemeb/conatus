"""Utilities for parsing inputs."""

from __future__ import annotations

import sys
from collections import OrderedDict
from typing import TYPE_CHECKING, Any

from conatus_common.errors import WrongArgsToAgentRunError
from toolslurp.utils.function_info_types import ParamKind
from toolslurp.utils.type_hint_handling import process_typehint
from toolslurp.utils.validation import validate_params

from conatus_core.runtime.state import RuntimeState
from conatus_core.runtime.variable import RuntimeVariable

if TYPE_CHECKING:
    from conatus_common._types import ParamType, TypeOfType

    from conatus_core.tasks._types import ExpectedInputForm, ExpectedOutputForm
    from conatus_core.tasks.config import ConsolidatedTaskConfig
    from conatus_core.tasks.definition import TaskDefinition

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )


class ProcessedInputsOutputs(TypedDict):
    """The processed inputs and outputs of a task.

    Convenience [`TypedDict`][typing.TypedDict] to simplify the handling of
    inputs and outputs in the constructor of [`BaseTask`
    ][conatus_core.tasks.base.BaseTask].
    """

    inputs_with_positions: OrderedDict[
        str, tuple[TypeOfType, ParamKind, bool, str]
    ]
    """The normalized inputs of the task.

    The structure of the dictionary is as follows:
    ```python
    {
        "input_name": (input_type, ParamKind, is_required, description),
    }
    ```
    Where `input_type` is the type of the input, `ParamKind` is the kind of
    the input (positional, keyword, or positional-only), `is_required` is
    a boolean indicating whether the input is required, and `description` is
    the description of the input.
    """

    inputs_are_predefined: bool
    """Whether the inputs are predefined."""

    inputs_form: ExpectedInputForm
    """The form of the inputs of the task (singleton, list, or dictionary)."""

    outputs_with_positions: OrderedDict[str, tuple[TypeOfType, str]]
    """The normalized outputs of the task.

    The structure of the dictionary is as follows:
    ```python
    {
        "output_name": (output_type, description),
    }
    ```
    Where `output_type` is the type of the output, and `description` is the
    description of the output.
    """

    outputs_form: ExpectedOutputForm
    """The form of the outputs of the task (singleton, list, or dictionary)."""

    predefined_inputs: OrderedDict[str, RuntimeVariable] | None
    """The predefined inputs of the task."""


def get_inputs_with_positions(
    inputs: OrderedDict[str, TypeOfType],
    inputs_form: ExpectedInputForm,
) -> OrderedDict[str, tuple[TypeOfType, ParamKind, bool, str]]:
    """Get the inputs with their positions.

    Args:
        inputs: The inputs to the task.
        inputs_form: The form of the inputs.

    Returns:
        The inputs with their positions.
    """
    kind_mapping = {
        "none": ParamKind.VAR_POSITIONAL,
        "singleton": ParamKind.POSITIONAL_OR_KEYWORD,
        "list": ParamKind.VAR_POSITIONAL,
        "dict": ParamKind.VAR_KEYWORD,
    }
    return OrderedDict(
        {
            input_name: (input_type, kind_mapping[inputs_form], True, "")
            for input_name, input_type in inputs.items()
        }
    )


def process_inputs_outputs(
    inputs: dict[str, TypeOfType] | list[TypeOfType] | TypeOfType | None,
    outputs: dict[str, TypeOfType] | list[TypeOfType] | TypeOfType | None,
    starting_variables: list[ParamType] | dict[str, ParamType] | None,
    *,
    max_var_repr_len: int,
) -> ProcessedInputsOutputs:
    """Process the inputs and outputs of the task.

    Args:
        inputs: The inputs to the task.
        outputs: The outputs of the task.
        starting_variables: The starting variables of the task.
        max_var_repr_len: The maximum length of the variable representation.

    Returns:
        The normalized inputs and outputs of the task.

    Raises:
        ValueError: If both `inputs` and `starting_variables` are
            provided.
    """
    if inputs is not None and starting_variables is not None:
        msg = (
            "You provided both 'inputs' and 'starting_variables'. "
            "Please provide only one of them."
        )
        raise ValueError(msg)
    if starting_variables is not None:
        inputs_are_predefined = True
        predefined_inputs, _, inputs_form = (
            RuntimeState.process_unstructured_inputs_or_outputs(
                in_or_outputs=starting_variables,
                kind_of_in_outputs="starting_variables",
                max_var_repr_len=max_var_repr_len,
            )
        )
        normalized_inputs = OrderedDict(
            {
                input_.name: input_.type_hint
                for input_ in predefined_inputs.values()
            }
        )

    else:
        normalized_inputs, _, inputs_form = (
            RuntimeState.process_unstructured_inputs_or_outputs(
                in_or_outputs=inputs,
                kind_of_in_outputs="input_types",
                max_var_repr_len=max_var_repr_len,
            )
        )
        inputs_are_predefined = False
        predefined_inputs = None
    normalized_outputs, _, outputs_form = (
        RuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs=outputs,
            kind_of_in_outputs="output_types",
            max_var_repr_len=max_var_repr_len,
        )
    )
    inputs_with_positions = get_inputs_with_positions(
        inputs=normalized_inputs,
        inputs_form=inputs_form,
    )
    if normalized_outputs == OrderedDict({"result": Any}):
        outputs_with_positions: OrderedDict[str, tuple[TypeOfType, str]] = (
            OrderedDict(
                {
                    "result": (Any, "Put here any result you want to return."),
                }
            )
        )
    else:
        outputs_with_positions = OrderedDict(
            {
                name: (
                    output_type,
                    "Result of the following type: "
                    f"{process_typehint(output_type, 'str')}",
                )
                for name, output_type in normalized_outputs.items()
            }
        )
    return ProcessedInputsOutputs(
        inputs_with_positions=inputs_with_positions,
        inputs_are_predefined=inputs_are_predefined,
        inputs_form=inputs_form,
        outputs_with_positions=outputs_with_positions,
        outputs_form=outputs_form,
        predefined_inputs=predefined_inputs,
    )


def extract_starting_variables(
    definition: TaskDefinition,
    config: ConsolidatedTaskConfig,
    *args: ParamType,
    **kwargs: ParamType,
) -> OrderedDict[str, RuntimeVariable]:
    """Extract the starting variables from the arguments passed Agent.run.

    We perform some checks to make sure that the arguments are correct:

    * No inputs:
        * If the agent expects no inputs, we check that the user did not
        provide any inputs.
    * Singleton inputs:
        * If the agent expects a single input, we check that the user
        provided only one input.
        * If the user provided a keyword argument, we check that the
        keyword argument is the same as the auto-generated name of the
        input.
    * List inputs:
        * If the agent expects a list of inputs, we check that the user
        provided the correct number of inputs.
        * If the user provided keyword arguments, we check that the
        keyword arguments are the same as the auto-generated names of
        the inputs.
    * Dictionary inputs:
        * If the agent expects a dictionary of inputs, we check that the
        user provided the correct number of inputs.
        * If the user provided keyword arguments, we check that the
        keyword arguments are the same as the auto-generated names of
        the inputs.

    !!! warning "No type checking"

        At this time, we do not perform any type checking on the inputs.

    Args:
        definition: The definition of the task.
        config: The configuration of the task.
        args: The arguments.
        kwargs: The keyword arguments.

    Returns:
        The starting variables.

    Raises:
        WrongArgsToAgentRunError: If the arguments are not correct.
    """
    # We use this variable in order to duplicate our code too much
    dict_of_param_type: OrderedDict[str, ParamType]

    match definition.inputs_form:
        case "none":
            if len(args) > 0 or len(kwargs) > 0:
                msg = (
                    "You provided inputs, but the agent does not expect "
                    "any inputs. Please remove the inputs."
                )
                raise WrongArgsToAgentRunError(msg)
            return OrderedDict()
        case "singleton":
            return extract_singleton_inputs(
                definition,
                config,
                *args,
                **kwargs,
            )
        case "list":
            if len(kwargs) > 0:
                msg = (
                    "You provided keyword arguments, but the agent expects "
                    "a list of inputs. Please provide the inputs as a list."
                )
                raise WrongArgsToAgentRunError(msg)
            if len(args) != len(definition.inputs):
                msg = (
                    "The number of inputs you provided does not match the "
                    "expected number of inputs. Please provide the correct "
                    "number of inputs."
                )
                raise WrongArgsToAgentRunError(msg)
            dict_of_param_type = OrderedDict(
                zip(definition.inputs, args, strict=True)
            )
        case "dict":
            if set(definition.inputs.keys()) != set(kwargs.keys()):
                msg = (
                    "The inputs you provided do not match the expected "
                    "inputs. Please provide the inputs with the"
                    " correct names.\n"
                    f"Expected inputs: {list(definition.inputs.keys())}\n"
                    f"Provided inputs: {list(kwargs.keys())}"
                )
                raise WrongArgsToAgentRunError(msg)
            dict_of_param_type = OrderedDict(kwargs)
        case _:
            param_prepared_list = [
                (k, v[1], v[2])
                for k, v in definition.inputs_with_positions.items()
            ]
            dict_of_param_type = validate_params(
                param_prepared_list, args, kwargs
            )

    return OrderedDict(
        {
            k: RuntimeVariable(
                name=k,
                value=v,
                type_hint=definition.inputs[k],
                imported=True,
                max_var_repr_len=config.max_var_repr_len,
                initial_step=0,
            )
            for k, v in dict_of_param_type.items()
        }
    )


def extract_singleton_inputs(
    definition: TaskDefinition,
    config: ConsolidatedTaskConfig,
    *args: ParamType,
    **kwargs: ParamType,
) -> OrderedDict[str, RuntimeVariable]:
    """Extract the singleton inputs from the arguments passed Agent.run.

    See the documentation of [`extract_starting_variables`
    ][conatus_core.tasks.callable_parsing.parse_inputs.extract_starting_variables]
    for more information.

    Args:
        definition: The definition of the task.
        config: The configuration of the task.
        args: The arguments.
        kwargs: The keyword arguments.

    Returns:
        The singleton inputs.

    Raises:
        WrongArgsToAgentRunError: If the arguments are not correct.
    """
    arg_key = next(iter(definition.inputs.keys()))
    dict_of_param_type: OrderedDict[str, ParamType]
    if (len(args) + len(kwargs)) > 1:
        msg = (
            "You provided more than one input, but the agent "
            "expects only one input. Please provide only one input."
        )
        raise WrongArgsToAgentRunError(msg)
    if len(args) > 0:
        dict_of_param_type = OrderedDict({arg_key: args[0]})
    elif len(kwargs) > 0:
        if kwargs.keys() != definition.inputs.keys():
            msg = (
                "Your agent expects one input, "
                f"whose auto-generated name is {arg_key}.\n"
                "You provided an input with name"
                f" {next(iter(kwargs.keys()))}.\n"
                "Please provide the input with the correct name,"
                " or just pass the input without the keyword."
            )
            raise WrongArgsToAgentRunError(msg)
        dict_of_param_type = OrderedDict(kwargs)
    else:
        msg = (
            "You provided no inputs, but the agent expects one input. "
            "Please provide the input."
        )
        raise WrongArgsToAgentRunError(msg)

    return OrderedDict(
        {
            k: RuntimeVariable(
                name=k,
                value=v,
                type_hint=definition.inputs[k],
                imported=True,
                max_var_repr_len=config.max_var_repr_len,
                initial_step=0,
            )
            for k, v in dict_of_param_type.items()
        }
    )
