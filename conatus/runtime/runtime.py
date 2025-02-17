"""Runtime for the agent."""

from collections import OrderedDict
from collections.abc import Iterable
from typing import TYPE_CHECKING, cast

from pydantic import (
    BaseModel,
    ValidationError,
    create_model,
)
from pydantic._internal._model_construction import ModelMetaclass

from conatus._types import ParamType, TypeOfType
from conatus.actions.action import Action
from conatus.runtime.state import RuntimeState
from conatus.runtime.variable import RuntimeVariable
from conatus.tasks.config import ConsolidatedTaskConfig, TaskConfig
from conatus.utils.common_types import (
    ArbitraryBaseModel,
    JSONType,
    cfg_all_types,
)
from conatus.utils.errors import AvailableActionNotFoundError

if TYPE_CHECKING:
    from pydantic.fields import FieldInfo


# NOTE: Maybe worth splitting into a general runtime for the agent and a
# sub-runtime that actions get access to?


class ActionAvailability(BaseModel):
    """Keys relating to the availability of actions."""

    always: list[str]
    """Keys of the actions that are always available to the agent."""

    sometimes: list[str]
    """Keys of the actions that are sometimes available to the agent."""

    now: list[str]
    """Keys of the actions that are currently available to the agent."""

    not_now: list[str]
    """Keys of the actions that are not currently available to the agent."""

    def __init__(
        self,
        actions_dict: dict[str, Action],
        compatible_variables_matrix: dict[str, set[str]],
    ) -> None:
        """Initialize the ActionAvailability.

        Args:
            actions_dict: The actions.
            compatible_variables_matrix: The matrix of compatible variables for
                each parameter.
        """
        always_actions: list[str] = []
        sometimes_actions: list[str] = []
        unavailable_actions: list[str] = []
        for action_name, action in actions_dict.items():
            if action.always_available:
                always_actions.append(action_name)
            else:
                sometimes_actions.append(action_name)
        available_actions = always_actions.copy()
        for action_name in sometimes_actions:
            if all(
                len(compatible_variables_matrix[key]) > 0
                for key in actions_dict[action_name].discriminator_keys
            ):
                available_actions.append(action_name)
            else:
                unavailable_actions.append(action_name)
        super().__init__(
            always=always_actions,
            sometimes=sometimes_actions,
            now=available_actions,
            not_now=unavailable_actions,
        )


class Runtime(ArbitraryBaseModel):
    """Runtime for Agents."""

    state: RuntimeState
    """State of the agent."""

    actions_dict: dict[str, Action]
    """Actions."""

    action_availability: ActionAvailability
    """Keys relating to the availability of actions."""

    parameter_validation_model: ModelMetaclass
    """Model used to perform type checking of the input parameters."""

    compatible_variables_matrix: dict[str, set[str]]
    """Matrix of compatible variables for each parameter."""

    config: ConsolidatedTaskConfig
    """Configuration for the run.

    For more information, see [`ConsolidatedTaskConfig`
    ][conatus.tasks.config.ConsolidatedTaskConfig].
    """

    @staticmethod
    def create_parameter_validation_model(
        actions: dict[str, Action],
    ) -> ModelMetaclass:
        """Create the parameter validation model.

        This model is used to perform duck-typing type checking of the input
        parameters. It contains all the parameters of all the actions. The
        model will be used, one variable at a time, to check which of the
        parameters are compatible with the variable.

        Args:
            actions: The actions to create the parameter validation model for.

        Returns:
            The parameter validation model.
        """
        all_fields_all_actions: dict[str, tuple[type, FieldInfo]] = {}
        for action_name, action in actions.items():
            fields = action._pydantic_models.all_fields  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
            for field_name, (field_type, field_info) in fields.items():
                id_field = f"{action_name}${field_name}"
                all_fields_all_actions[id_field] = (field_type, field_info)

        return create_model(
            "ParameterValidationModel",
            __config__=cfg_all_types,
            __doc__=None,
            __base__=None,
            __module__=__name__,
            __validators__=None,
            __cls_kwargs__=None,
            **all_fields_all_actions,
        )

    @staticmethod
    def compute_compatible_variables_matrix(
        variables: OrderedDict[str, RuntimeVariable],
        model: ModelMetaclass,
        *,
        from_existing: dict[str, set[str]] | None = None,
    ) -> dict[str, set[str]]:
        """Create the compatible variables matrix.

        The matrix is a dictionary where each key is the name of an action
        parameter (of the form "action_name$parameter_name") and the value is a
        list of the names of the variables that are compatible with that
        parameter.

        We do so by passing every variable in a Pydantic model that has all the
        parameters of all the actions. If the variable is not compatible with
        a parameter, we remove it from the list of compatible variables for
        that parameter.

        Args:
            variables: The initial variables.
            model: The parameter validation model.
            from_existing: The existing compatible variables matrix to update,
                if we are updating the matrix.

        Returns:
            The compatible variables matrix.
        """
        parameters = list(model.model_fields.keys())
        compatible_variables_matrix = (
            {param: cast("set[str]", set()) for param in parameters}
            if from_existing is None
            else from_existing
        )
        for var_name, var in variables.items():
            # We start by assuming all variables are compatible with all
            # parameters, and remove every time Pydantic tells us that the
            # variable is not compatible with a parameter.
            parameters_copy = parameters.copy()
            try:
                _ = model(**dict.fromkeys(parameters_copy, var.value))  # pyright: ignore[reportAny]
            except ValidationError as error:
                for e in error.errors():
                    bad_param = str(e["loc"][0])
                    parameters_copy.remove(bad_param)
                    # If the variable is not compatible with the parameter
                    # anymore, we remove it from the compatible variables
                    # matrix.
                    if (
                        from_existing is not None
                        and bad_param in compatible_variables_matrix
                        and var_name in compatible_variables_matrix[bad_param]
                    ):
                        compatible_variables_matrix[bad_param].remove(var_name)
            # If the variable is compatible with the parameter, we add it to
            # the compatible variables matrix.
            for param in parameters_copy:
                compatible_variables_matrix[param].add(var_name)
        return compatible_variables_matrix

    def format_compatibility_matrix_for_json_schema(
        self,
    ) -> dict[str, dict[str, list[str]]]:
        """Format the compatibility matrix for JSON schema.

        This is essentially a translation layer between the Pydantic
        compatibility model for all parameters of all actions, which
        we need to keep as a monolith here for performance reasons,
        and the individual Pydantic JSON schemas for each action.

        Returns:
            The formatted compatibility matrix.
        """
        formatted_matrix: dict[str, dict[str, list[str]]] = {}
        for k, v in self.compatible_variables_matrix.items():
            split = k.split("$")
            fn, param = split[0:2]
            if fn not in formatted_matrix:
                formatted_matrix[fn] = {}
            formatted_matrix[fn][param] = list(v)
        return formatted_matrix

    def resolve_var_or_ref(
        self, str_or_ref: str, action_name: str, param_name: str
    ) -> tuple[bool, str]:
        """Resolve a variable reference to its value.

        Note that this is little more complex than simply checking if the
        string is a reference to a variable, since we need to make sure that
        the reference is compatible with the parameter of the action.

        In other words, even if there is a variable with the `str_or_ref`
        name in the runtime, it will not be returned if it is not compatible
        with the parameter of the action.

        Args:
            str_or_ref: The string or reference to resolve.
            action_name: The name of the action
            param_name: The name of the parameter.

        Returns:
            (bool): Whether the string is a reference.
            (str): The name of the variable if it is a reference, or the string
                itself if it is not.
        """
        var_ref_split = str_or_ref.split("<<var:")
        compatible_vars_for_this_param = self.compatible_variables_matrix[
            f"{action_name}${param_name}"
        ]
        if (
            len(var_ref_split) > 1
            and (candidate_reference := var_ref_split[1].split(">>")[0])
            and (candidate_reference in compatible_vars_for_this_param)
        ):
            return True, candidate_reference
        return False, str_or_ref

    def process_one_llm_response(
        self, action_name: str, params: dict[str, JSONType]
    ) -> list[str]:
        """Process one LLM response.

        This function processes one LLM response and returns the names of the
        variables that are the results of the action.

        Args:
            action_name: The name of the action.
            params: The parameters of the action.

        Returns:
            The names of the variables that are the results of the action.

        Raises:
            AvailableActionNotFoundError: If the action is not found in the
                available actions.
            TypeError: If the action returns a list of results, but the function
                does not return an iterable.
        """
        is_reference_call: list[str] = []
        # This is the dictionary used for the Python pretty-printing of the
        # instructions.
        params_for_instruction: dict[str, JSONType | RuntimeVariable] = cast(
            "dict[str, JSONType | RuntimeVariable]", params.copy()
        )
        # This is the dictionary used for the actual execution of the action.
        resolved_params: dict[str, ParamType] = cast(
            "dict[str, ParamType]", params.copy()
        )
        for param_name, param_value in params.items():
            if isinstance(param_value, str):
                is_reference, resolved_value = self.resolve_var_or_ref(
                    param_value, action_name, param_name
                )
                if is_reference:
                    is_reference_call.append(param_name)
                    val = self.state.variables[resolved_value].value
                    params_for_instruction[param_name] = self.state.variables[
                        resolved_value
                    ]
                    resolved_params[param_name] = val
                else:
                    params_for_instruction[param_name] = f'"{param_value}"'
            elif param_value is None:
                del params_for_instruction[param_name]
        try:
            action = self.available_actions_dict[action_name]
        except KeyError:
            msg = f"Action {action_name} not found in available actions."
            raise AvailableActionNotFoundError(msg) from None

        # TODO(lemeb): Implement the logic of returning the results to an
        # existing variable.
        # CTUS-49
        results = action(**resolved_params)
        rets = action._function_info.returns  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
        # If we know we expect a tuple of results, we can safely assume that
        # the action returns a list of results.
        if isinstance(rets, list):
            if not isinstance(results, Iterable):  # pragma: no cover
                msg = (
                    f"Action {action_name} should return a list of results, "
                    f"as indicated by {rets}, but it does not, since "
                    f"it returns {results}."
                    "This is a bug in the action implementation."
                    "Please report it."
                )
                raise TypeError(msg)
            results_as_list = results
        else:
            results_as_list = [results]
        results_for_instruction: list[tuple[str, TypeOfType]] = []
        results_variable_names: list[str] = []
        for result in results_as_list:
            var = self.state.add_result(result)
            results_for_instruction.append((var.name, var.type_hint))
            results_variable_names.append(var.name)
        self.state.add_json_instruction(
            action_name, params_for_instruction, results_for_instruction
        )
        return results_variable_names

    def process_llm_responses(
        self, llm_responses: list[tuple[str, dict[str, JSONType]]]
    ) -> None:
        """Process the LLM responses."""
        variables_to_process: list[str] = []
        for action_name, params in llm_responses:
            results_variable_names = self.process_one_llm_response(
                action_name, params
            )
            variables_to_process.extend(results_variable_names)
        self.compatible_variables_matrix = (
            self.compute_compatible_variables_matrix(
                self.state.variables,
                self.parameter_validation_model,
                from_existing=self.compatible_variables_matrix,
            )
        )
        self.action_availability = ActionAvailability(
            actions_dict=self.actions_dict,
            compatible_variables_matrix=self.compatible_variables_matrix,
        )

    def __init__(
        self,
        *,
        state: RuntimeState | None = None,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | OrderedDict[str, RuntimeVariable]
        | None = None,
        actions: list[Action],
        config: ConsolidatedTaskConfig | TaskConfig,
        expected_input_types: OrderedDict[str, TypeOfType] | None = None,
    ) -> None:
        """Initialize the Runtime.

        Args:
            state: The state of the agent. If provided, the starting variables
                will be ignored.
            starting_variables: The starting variables. If provided, and the
                state is not provided, the state will be created from these
                variables.
            actions: The actions.
            config: The configuration of the run. If the user provides a
                [`TaskConfig`][conatus.tasks.config.TaskConfig], we will
                consolidate it with the default values.
            expected_input_types: The expected input types, as a dictionary of
                variable names and their types. If provided, we will use this
                dictionary to compare the types of the starting variables with
                the expected input types.
        """
        actions_dict = {action.name: action for action in actions}
        if not isinstance(config, ConsolidatedTaskConfig):
            config = ConsolidatedTaskConfig(user_provided_config=config)
        state = state or RuntimeState(
            starting_variables=starting_variables,
            config=config,
            expected_input_types=expected_input_types,
        )
        parameter_validation_model = self.create_parameter_validation_model(
            actions_dict
        )
        compatible_variables_matrix = self.compute_compatible_variables_matrix(
            state.variables, parameter_validation_model
        )
        action_availability = ActionAvailability(
            actions_dict=actions_dict,
            compatible_variables_matrix=compatible_variables_matrix,
        )

        data = {
            "state": state,
            "actions_dict": actions_dict,
            "action_availability": action_availability,
            "parameter_validation_model": parameter_validation_model,
            "compatible_variables_matrix": compatible_variables_matrix,
            "config": config,
        }

        super().__init__(**data)

    @property
    def variables(self) -> OrderedDict[str, RuntimeVariable]:
        """Get the variables."""
        return self.state.variables

    @property
    def available_actions(self) -> list[Action]:
        """Get the available actions."""
        return [
            self.actions_dict[name] for name in self.action_availability.now
        ]

    @property
    def unavailable_actions(self) -> list[Action]:
        """Get the unavailable actions."""
        return [
            self.actions_dict[name] for name in self.action_availability.not_now
        ]

    @property
    def available_actions_dict(self) -> dict[str, Action]:
        """Get the available actions as a dictionary."""
        return {
            name: self.actions_dict[name]
            for name in self.action_availability.now
        }

    @property
    def actions(self) -> list[Action]:
        """Get the actions."""
        return list(self.actions_dict.values())
