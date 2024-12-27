"""Runtime for Agents."""

from collections import OrderedDict
from typing import TYPE_CHECKING, cast

from pydantic import ValidationError
from pydantic._internal._model_construction import ModelMetaclass
from pydantic.main import create_model

from conatus.actions.action import Action
from conatus.actions.utils.type_hint_handling import ParamType
from conatus.agents.state import AgentState, AgentVariable
from conatus.utils.common_types import (
    ArbitraryBaseModel,
    cfg_all_types,
)

if TYPE_CHECKING:
    from pydantic.fields import FieldInfo


# NOTE: Maybe worth splitting into a general runtime for the agent and a
# sub-runtime that actions get access to?


class AgentRuntime(ArbitraryBaseModel):
    """Runtime for Agents.

    Note that this class is frozen, and meant to be modified only through
    its static methods.
    """

    state: AgentState
    """State of the agent."""

    actions_dict: dict[str, Action]
    """Actions."""

    always_available_actions: list[Action]
    """Actions that are always available to the agent."""

    sometimes_available_actions: list[Action]
    """Actions that are sometimes available to the agent."""

    parameter_validation_model: ModelMetaclass
    """Model used to perform type checking of the input parameters."""

    compatible_variables_matrix: dict[str, list[str]]
    """Matrix of compatible variables for each parameter."""

    max_var_repr_len: int | None
    """The maximum length of the string representation of a variable."""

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
    def initial_compatible_variables_matrix(
        variables: OrderedDict[str, AgentVariable], model: ModelMetaclass
    ) -> dict[str, list[str]]:
        """Create the initial compatible variables matrix.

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

        Returns:
            The compatible variables matrix.
        """
        parameters = list(model.model_fields.keys())
        compatible_variables_matrix = {
            param: cast("list[str]", []) for param in parameters
        }
        for var_name, var in variables.items():
            parameters_copy = parameters.copy()
            try:
                _ = model(**dict.fromkeys(parameters_copy, var.value))  # pyright: ignore[reportAny]
            except ValidationError as error:
                for e in error.errors():
                    parameters_copy.remove(str(e["loc"][0]))
            for param in parameters_copy:
                compatible_variables_matrix[param].append(var_name)
        return compatible_variables_matrix

    @staticmethod
    def get_always_available_actions(
        actions: list[Action],
    ) -> tuple[list[Action], list[Action]]:
        """Get the actions that are always available to the agent.

        An action is always available if all its parameters are either
        JSON-serializable or optional.

        Returns:
            (list[Action]): The actions that are always available to the agent.
            (list[Action]): The actions that are sometimes available
                to the agent.
        """
        always_actions = [
            action for action in actions if action.always_available
        ]

        sometimes_actions = set(actions) - set(always_actions)
        return list(always_actions), list(sometimes_actions)

    def __init__(
        self,
        *,
        starting_variables: list[ParamType] | dict[str, ParamType] | None,
        actions: list[Action],
        max_var_repr_len: int | None = None,
    ) -> None:
        """Initialize the AgentRuntime."""
        actions_dict = {action.name: action for action in actions}
        state = AgentState(
            starting_variables=starting_variables,
            max_var_repr_len=max_var_repr_len,
        )
        parameter_validation_model = self.create_parameter_validation_model(
            actions_dict
        )
        compatible_variables_matrix = self.initial_compatible_variables_matrix(
            state.variables, parameter_validation_model
        )
        always_available_actions, sometimes_available_actions = (
            self.get_always_available_actions(actions)
        )
        data = {
            "state": state,
            "always_available_actions": always_available_actions,
            "sometimes_available_actions": sometimes_available_actions,
            "actions_dict": actions_dict,
            "parameter_validation_model": parameter_validation_model,
            "compatible_variables_matrix": compatible_variables_matrix,
            "max_var_repr_len": max_var_repr_len,
        }

        super().__init__(**data)

    @property
    def currently_available_actions(self) -> list[Action]:
        """Get the actions available to the agent.

        Returns:
            list[Action]: The actions available to the agent at the current
               step.
        """
        available_actions = self.always_available_actions.copy()
        for action in self.sometimes_available_actions:
            if all(
                len(self.compatible_variables_matrix[key]) > 0
                for key in action.discriminator_keys
            ):
                available_actions.append(action)
        return available_actions

    @property
    def variables(self) -> OrderedDict[str, AgentVariable]:
        """Get the variables."""
        return self.state.variables
