"""Agents (let's see where it goes)."""

from collections import OrderedDict
from collections.abc import Callable
from typing import Literal, cast

from conatus.actions.action import Action, ActionBlueprint, action
from conatus.actions.utils.type_hint_handling import ParamType, TypeOfType
from conatus.agents.ai_interface import AIInterface
from conatus.agents.models.open_ai import OpenAIModel
from conatus.agents.prompt import Prompt
from conatus.agents.runtime import AgentRuntime
from conatus.agents.state import AgentState, AgentVariable
from conatus.agents.task import AgentTask
from conatus.utils.common_types import (
    InvariantJSONDict,
    JSONType,
)
from conatus.utils.errors import (
    EmptyActionListError,
    NotRetrievableActionLacksReasonError,
)
from conatus.utils.logger import logger


def to_ith(i: int) -> str:
    """Convert an integer to its ordinal form.

    Args:
        i: The integer to convert.

    Returns:
        The ordinal form of the integer.
    """
    suffixes = {1: "st", 2: "nd", 3: "rd"}
    return f"{i + 1}{suffixes.get(i + 1, 'th')}"


type ExpectedOutputType = Literal["none", "singleton", "list", "dict"]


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

    output_type: ExpectedOutputType
    """The type of the output of the agent."""

    model: OpenAIModel
    """The model to use for the agent."""

    @staticmethod
    def normalize_outputs(
        output: dict[str, TypeOfType] | list[TypeOfType] | TypeOfType | None,
    ) -> tuple[OrderedDict[str, TypeOfType], ExpectedOutputType]:
        """Normalize the outputs to an ordered dictionary.

        Args:
            output: The output to normalize.

        Returns:
            The normalized outputs.
        """
        match output:
            case None:
                return OrderedDict(), "none"
            case list():
                output = cast("list[TypeOfType]", output)
                return OrderedDict(
                    {f"output_{i}": var for i, var in enumerate(output)}
                ), "list"
            case dict():
                output = cast("dict[str, TypeOfType]", output)
                return OrderedDict(output), "dict"
            case _:
                return OrderedDict({"output": output}), "singleton"

    @staticmethod
    def normalize_actions(
        maybe_actions: list[
            Action | ActionBlueprint | Callable[..., ParamType]
        ],
    ) -> list[Action]:
        """Normalize the values of the 'actions' parameter to a list of actions.

        Args:
            maybe_actions: The list of actions, or action-like objects that
                need to be cast to actions.

        Returns:
            The list of actions instances.

        Raises:
            NotRetrievableActionLacksReasonError: If an action is not
                retrievable and lacks a reason why.
        """
        new_actions_list: list[Action] = []

        # We prepare the groundwork for the warning message in case at least
        # one action is not retrievable.
        at_least_one_not_retrievable = False
        msg = (
            "\n⚠️IMPORTANT: You can run the agent, but you will NOT be"
            " able to write a recipe with it.\n"
            "This is because you have at least one action that cannot"
            " be retrieved:\n\n"
        )

        for i, maybe_action in enumerate(maybe_actions):
            # First, convert all the
            new_action: Action
            is_action_instance = isinstance(maybe_action, Action)
            is_action_subclass = isinstance(maybe_action, type) and issubclass(
                maybe_action, Action
            )
            if (not is_action_instance) and (not is_action_subclass):
                new_action = action(maybe_action)
            elif is_action_subclass:
                maybe_action = cast("ActionBlueprint", maybe_action)
                new_action = cast("Action", maybe_action(direct_execute=False))
            else:
                new_action = cast("Action", maybe_action)

            new_actions_list.append(new_action)
            if new_action._recipe_retrievable is False:  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
                msg += f"- {new_action._origin_qualname} "  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
                msg += f"({to_ith(i)} in your list)\n"
                at_least_one_not_retrievable = True
                match new_action._reason_why_not_retrievable:  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
                    case "within_locals":
                        msg += (
                            "  It is within the locals of a function. \n"
                            "  You will not be able to write a recipe with it "
                            "unless you move it outside of that function."
                        )
                    case "within_main":  # pragma: no cover
                        msg += (
                            "  It is within the main block of a script. \n"
                            "  You will not be able to write a recipe with it "
                            "unless you move it to a file."
                        )
                    case "changes_not_json_serializable":
                        msg += (
                            "  Some of its attributes have changed, and "
                            "these new attributes are not JSON serializable.\n"
                            "  You will not be "
                            "able to write a recipe with it unless you: \n"
                            "    1. Do not perform any changes to the action's "
                            "attributes before passing it to the agent, \n"
                            "    2. If you do need to perform changes,"
                            " make sure "
                            "that the new values are JSON serializable."
                        )
                    case None:  # pragma: no branch
                        msg += (
                            "⚠️ The action lacks a reason why it is not "
                            "retrievable. This is a bug. Please report it."
                        )
                        raise NotRetrievableActionLacksReasonError(msg)

        if at_least_one_not_retrievable:
            logger.warning(msg + "\n")
        return new_actions_list

    def __init__(
        self,
        task: str,
        actions: list[Action | ActionBlueprint | Callable[..., ParamType]],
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
        if len(actions) == 0:
            msg = (
                "You provided an empty list of actions. "
                "Please provide at least one action."
            )
            raise EmptyActionListError(msg)
        actions_as_list: list[Action] = self.normalize_actions(actions)
        self.output, self.output_type = self.normalize_outputs(output)

        self.model = self._get_model(model)
        self.task = AgentTask(
            user_prompt=task,
            expected_output=self.output,
        )
        self.runtime = AgentRuntime(
            starting_variables=starting_variables,
            actions=actions_as_list,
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
            case None:  # pragma: no branch
                return OpenAIModel("gpt-4o")

    @property
    def variables(self) -> dict[str, AgentVariable]:
        """The variables of the agent."""
        return self.runtime.variables

    @property
    def state(self) -> AgentState:
        """The state of the agent."""
        return self.runtime.state

    @property
    def actions(self) -> list[Action]:
        """The actions of the agent."""
        return self.runtime.actions

    @property
    def available_actions(self) -> list[Action]:
        """The actions available to the agent at the current step."""
        return self.runtime.available_actions

    @property
    def unavailable_actions(self) -> list[Action]:
        """The actions unavailable to the agent at the current step."""
        return self.runtime.unavailable_actions

    @property
    def current_prompt(self) -> Prompt:
        """The current prompt."""
        return self.ai_interface.prompt

    def new_ai_interface(self) -> None:
        """Create a new step."""
        self.ai_interface = AIInterface(
            task=self.task,
            runtime=self.runtime,
            model=self.model,
        )

    def submit_llm_responses_to_runtime(
        self,
        llm_responses: list[
            tuple[str, dict[str, JSONType] | InvariantJSONDict]
        ],
    ) -> None:
        """Submit the LLM responses to the runtime."""
        self.ai_interface.submit_llm_responses_to_runtime(
            cast("list[tuple[str, dict[str, JSONType]]]", llm_responses)
        )
        self.new_ai_interface()

    def run(self) -> None:
        """Run the agent."""
        self.run_one_step()

    def run_one_step(self) -> None:
        """Run one step."""
        self.ai_interface.run_one_step()
        self.new_ai_interface()
