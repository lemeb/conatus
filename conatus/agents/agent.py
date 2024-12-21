"""Agents (let's see where it goes)."""

from collections import OrderedDict

from conatus.actions.action import Action
from conatus.actions.utils.type_hint_handling import ParamType, TypeOfType
from conatus.agents.runtime import AgentRuntime
from conatus.agents.state import AgentState, AgentVariable
from conatus.utils.errors import EmptyActionListError, NoAvailableActionsError


class AgentStep:
    """An agent step."""

    available_actions: list["Action"]
    """The actions available to the agent at the start of the step."""

    runtime: AgentRuntime
    """The runtime of the agent."""

    def __init__(
        self,
        available_actions: list["Action"],
        runtime: AgentRuntime,
    ) -> None:
        """Initialize the agent step.

        Args:
            available_actions: The actions available to the agent.
            runtime: The runtime of the agent.

        Raises:
            NoAvailableActionsError: If no actions are available.
        """
        if len(available_actions) == 0:
            msg = (
                "No available actions. This is likely due to the fact that "
                "you did not provide any variables that are required by the "
                "actions."
            )
            raise NoAvailableActionsError(msg)
        self.available_actions = available_actions
        self.runtime = runtime


class Agent:
    """LLM agent."""

    runtime: AgentRuntime
    """The runtime of the agent."""

    task: str
    """The task to perform."""

    current_step: AgentStep
    """The current step of the agent."""

    output: OrderedDict[str, TypeOfType]
    """The output of the agent."""

    @staticmethod
    def _handle_output(
        output: dict[str, TypeOfType] | list[TypeOfType] | None,
    ) -> OrderedDict[str, TypeOfType]:
        if output is None:
            return OrderedDict()
        if isinstance(output, list):
            return OrderedDict(
                {f"output_{i}": var for i, var in enumerate(output)}
            )
        return OrderedDict(output)

    def __init__(
        self,
        task: str,
        actions: list[Action],
        *,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | None = None,
        max_var_repr_len: int | None = None,
        output: dict[str, TypeOfType] | list[TypeOfType] | None = None,
    ) -> None:
        """Initialize the agent.

        Args:
            task: The task to perform.
            actions: The actions to perform.
            starting_variables: The variables to start with. Can be a list of
                variables, a dictionary of variables, or None.
            max_var_repr_len: The maximum length of the string
                representation of a variable.
            output: The expected output of the task. It should either be a
                dictionary of format {output_name: output_type} or a list of
                output types. If left blank, it will be up to the LLM to
                determine the expected output. If you want the agent to
                return `None`, you need to provide an empty list or dictionary.

        Raises:
            EmptyActionListError: If the list of actions is empty.
        """
        self.task = task
        if len(actions) == 0:
            msg = (
                "You provided an empty list of actions. "
                "Please provide at least one action."
            )
            raise EmptyActionListError(msg)
        self.runtime = AgentRuntime(
            starting_variables=starting_variables,
            actions=actions,
            max_var_repr_len=max_var_repr_len,
        )
        self.current_step = AgentStep(
            available_actions=self.runtime.currently_available_actions,
            runtime=self.runtime,
        )
        self.output = self._handle_output(output)

    @property
    def variables(self) -> dict[str, AgentVariable]:
        """The variables of the agent."""
        return self.runtime.variables

    @property
    def state(self) -> AgentState:
        """The state of the agent."""
        return self.runtime.state
