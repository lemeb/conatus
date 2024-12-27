"""Agents (let's see where it goes)."""

from collections import OrderedDict

from conatus.actions.action import Action
from conatus.actions.utils.type_hint_handling import ParamType, TypeOfType
from conatus.agents.ai_interface import AIInterface
from conatus.agents.models.open_ai import OpenAIModel
from conatus.agents.runtime import AgentRuntime
from conatus.agents.state import AgentState, AgentVariable
from conatus.agents.task import AgentTask
from conatus.utils.errors import (
    EmptyActionListError,
)


class Agent:
    """LLM agent."""

    runtime: AgentRuntime
    """The runtime of the agent."""

    task: AgentTask
    """The task to perform."""

    ai_interface: AIInterface
    """The AI interface of the agent."""

    output: OrderedDict[str, TypeOfType]
    """The output of the agent."""

    model: OpenAIModel
    """The model to use for the agent."""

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
        model: str | OpenAIModel | None = None,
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
            model: The model to use for the agent.

        Raises:
            EmptyActionListError: If the list of actions is empty.
        """
        self.model = self._get_model(model)
        self.output = self._handle_output(output)
        self.task = AgentTask(
            user_prompt=task,
            expected_output=self.output,
        )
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
        self.ai_interface = AIInterface(
            task=self.task,
            runtime=self.runtime,
            model=self.model,
        )

    @staticmethod
    def _get_model(model: str | OpenAIModel | None) -> OpenAIModel:
        """Get the model.

        Args:
            model: The model to get.

        Returns:
            The model.
        """
        match model:
            case str():
                return OpenAIModel(model)
            case OpenAIModel():
                return model
            case None:
                return OpenAIModel("gpt-4o")

    @property
    def variables(self) -> dict[str, AgentVariable]:
        """The variables of the agent."""
        return self.runtime.variables

    @property
    def state(self) -> AgentState:
        """The state of the agent."""
        return self.runtime.state
