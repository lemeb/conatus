"""Agents (let's see where it goes).

# Architecture notes

Here are how the responsibilities are distributed between the different
classes:

* `Agent`: The agent is the main class. It is the one that the user interacts
    with. It contains the task, the actions, the inputs, the outputs, the model,
    the runs, and the runtime. It is the one that the user will use to run the
    agent, and to access the results of the runs.
* `AgentTask`: The agent task is a data class that stores the task to perform,
    as well as the expected output of the task.
* `AgentRun`: The agent run is the class that handles the execution of
    the agent. It contains the writer, the current step, the AI interface, and
    the runtime. Its role is to coordinate the various components of the agent.
* `AIInterface`: The AI interface is the class that interacts with the OpenAI
    API.
* `AgentRuntime`: The agent runtime stores the computation state of the agent
    (e.g. the variables, the actions, the steps taken so far, which
    actions are compatible which which variables, etc.), and, given a LLM
    response, updates this state.
* `ActionAvailability`: The action availability stores the names of the actions
    that are available and unavailable at a given step.
* `AgentState`: The agent state stores the state of the variables at a given
    step, as well as the steps taken so far.
* `AgentStateStep`: The agent state step stores the instructions taken at a
    given step.
* `AgentInstruction`: The agent instruction stores the instruction taken at a
    given step: what action was taken, what variables were used, which variables
    were created or updated.
* `AgentVariable`: The agent variable stores the value of a variable at a given
    step, as well as its type hint and its value history.
"""

from collections import OrderedDict
from collections.abc import Callable
from typing import Literal, cast

from conatus.actions.action import Action, ActionBlueprint, action
from conatus.actions.preloaded.stdlib import terminate
from conatus.actions.utils.type_hint_handling import ParamType, TypeOfType
from conatus.agents.models.open_ai import OpenAIModel
from conatus.agents.prompt import Prompt
from conatus.agents.run import AgentRun
from conatus.agents.state import AgentState, AgentVariable
from conatus.agents.task import AgentTask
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


type ExpectedInputType = Literal["none", "singleton", "list", "dict"]
type ExpectedOutputType = ExpectedInputType


class Agent:
    """LLM agent."""

    # TASK

    task: AgentTask
    """The task to perform."""

    # ACTIONS

    actions: list[Action]
    """All actions available to the agent."""

    # INPUTS AND OUTPUTS

    inputs: OrderedDict[str, TypeOfType]
    """The inputs of the agent."""

    inputs_type: ExpectedInputType
    """The type of the inputs of the agent."""

    _inputs_are_predefined: bool
    """Whether the inputs are predefined or not.

    Set to `True` if `starting_variables` is provided in the constructor.
    Set to `False` if `inputs` is provided in the constructor.
    """

    _predefined_inputs: list[ParamType] | dict[str, ParamType] | None
    """The predefined inputs of the agent.

    These are the inputs that are provided in the `starting_variables`
    parameter of the constructor.

    If the inputs are not predefined, this is set to `None`.
    """

    outputs: OrderedDict[str, TypeOfType]
    """The outputs of the agent."""

    outputs_type: ExpectedOutputType
    """The type of the outputs of the agent."""

    # MODEL

    model: OpenAIModel
    """The model to use for the agent."""

    # RUNS AND RUN CONFIGURATION

    runs: list[AgentRun]
    """The runs of the agent.

    The list is ordered from the first run to the last run.
    """

    max_var_repr_len: int | None
    """The maximum length of the string representation of a variable."""

    @staticmethod
    def normalize_in_or_outputs(
        in_or_outputs: dict[str, TypeOfType]
        | list[TypeOfType]
        | TypeOfType
        | None,
        what_type_plural: Literal["inputs", "outputs"],
        *,
        convert_to_type_hints: bool = False,
    ) -> tuple[OrderedDict[str, TypeOfType], ExpectedInputType]:
        """Normalize the inputs (or outputs) to an ordered dictionary.

        Args:
            in_or_outputs: What was passed in the 'inputs' or 'outputs'
                parameter, and that needs to be normalized.
            what_type_plural: Whether we are normalizing inputs or outputs.
                Passed as a string in the plural form.
            convert_to_type_hints: Whether to convert the inputs / outputs to
                type hints.

        Returns:
            The normalized inputs / outputs.
        """
        what_type_sing = what_type_plural[:-1]
        match in_or_outputs:
            case None:
                return OrderedDict(), "none"
            case list():
                in_or_outputs = cast("list[TypeOfType]", in_or_outputs)
                if convert_to_type_hints:
                    in_or_outputs = [type(var) for var in in_or_outputs]
                return OrderedDict(
                    {
                        f"{what_type_sing}_{i}": var
                        for i, var in enumerate(in_or_outputs)
                    }
                ), "list"
            case dict():
                in_or_outputs = cast("dict[str, TypeOfType]", in_or_outputs)
                if convert_to_type_hints:
                    in_or_outputs = {
                        key: type(value) for key, value in in_or_outputs.items()
                    }
                return OrderedDict(in_or_outputs), "dict"
            case _:
                if convert_to_type_hints:
                    in_or_outputs = type(in_or_outputs)
                return OrderedDict({what_type_sing: in_or_outputs}), "singleton"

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
        inputs: dict[str, TypeOfType] | list[TypeOfType] | None = None,
        outputs: dict[str, TypeOfType] | list[TypeOfType] | None = None,
        model: str | OpenAIModel | None = None,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | None = None,
        max_var_repr_len: int | None = None,
    ) -> None:
        """Initialize the agent.

        You need to always pass two things to the agent:

        1. A task.
        2. A list of actions.

        You can also specify the inputs and outputs of the agents, so you can
        have guarantees about what the agent will have access to, and what the
        agent will return. Of course, what is true for the agent will also be
        true for the recipes that the agent will write:

        # Inputs

        You can specify inputs in two ways:

        * As type hints in the `inputs` parameter. This is equivalent to
            writing the signature of a function. If you do this, you will
            need to pass these inputs in the
            [`Agent.run`](../api/agent.md#conatus.agents.agent.Agent.run)
            method.
        * As variables in the `starting_variables` parameter. In this case, you
            will have to run
            [`Agent.run`](../api/agent.md#conatus.agents.agent.Agent.run)
            without any arguments. We will extract the type hints from these
            variables.

        Note that the two parameters are mutually exclusive. If you provide
        both, we will raise an error. In general, `inputs` is better when you
        want to write recipes, while `starting_variables` is better when you
        just want to run the agent without thinking about repeatability.

        # Outputs

        You can specify outputs through the `outputs` parameter. If you don't
        provide any outputs, we will let the LLM determine the outputs. If you
        want the agent to return `None`, you need to provide an empty list or
        dictionary.

        # Examples

        ## With `inputs` and `outputs` as type hints

        ```python
        from conatus.actions.preloaded.html_actions import (
            get_attributes_from_list,
            html_find_all,
            get_html_from_url,
        )
        from conatus.agents.agent import Agent

        agent = Agent(
            task="Get the attributes of all the links on a page",
            actions=[
                get_html_from_url,
                html_find_all,
                get_attributes_from_list,
            ],
            inputs={"url": str},
            outputs={"links": list[str]},
        )
        # Now you can run the agent with the inputs
        # result = agent.run(url="https://example.com")
        ```

        ## With `starting_variables` and `outputs` as type hints

        ```python
        from conatus.actions.preloaded.html_actions import (
            get_attributes_from_list,
            html_find_all,
            get_html_from_url,
        )
        from conatus.agents.agent import Agent

        agent = Agent(
            task="Get the attributes of all the links on a page",
            actions=[
                get_html_from_url,
                html_find_all,
                get_attributes_from_list,
            ],
            starting_variables={"url": "https://example.com"},
            outputs={"links": list[str]},
        )
        # Now you can run the agent without any arguments
        # result = agent.run()
        ```

        Args:
            task: The task to perform.
            actions: The actions to perform.
            inputs: The inputs to the task. Can be a list of type hints, a
                dictionary of type hints, or None. If you don't provide any
                inputs, you will not be able to pass any variables to the
                agent, or the recipe that you will generate from it. If you
                want to specify specific variables instead of type hints, you
                can use the `starting_variables` parameter instead.
            outputs: The expected output of the task. It should either be a
                dictionary of format {output_name: output_type} or a list of
                output types. If left blank, it will be up to the LLM to
                determine the expected output. If you want the agent to
                return `None`, you need to provide an empty list or dictionary.
            starting_variables: The variables to start with. Can be a list of
                variables, a dictionary of variables, or None.
            max_var_repr_len: The maximum length of the string
                representation of a variable, as it will be passed to the LLM.
            model: The model to use for the agent.

        Raises:
            EmptyActionListError: If the list of actions is empty.
            ValueError: If both `inputs` and `starting_variables` are provided.
        """
        if len(actions) == 0:
            msg = (
                "You provided an empty list of actions. "
                "Please provide at least one action."
            )
            raise EmptyActionListError(msg)
        self.actions = self.normalize_actions(actions)
        self.actions.append(terminate)

        if inputs is not None and starting_variables is not None:
            msg = (
                "You provided both 'inputs' and 'starting_variables'. "
                "Please provide only one of them."
            )
            raise ValueError(msg)
        if starting_variables is not None:
            self.inputs, self.inputs_type = self.normalize_in_or_outputs(
                starting_variables, "inputs", convert_to_type_hints=True
            )
            self._inputs_are_predefined = True
            self._predefined_inputs = starting_variables
        else:
            self.inputs, self.inputs_type = self.normalize_in_or_outputs(
                inputs, "inputs", convert_to_type_hints=False
            )
            self._inputs_are_predefined = False
            self._predefined_inputs = None
        self.outputs, self.outputs_type = self.normalize_in_or_outputs(
            outputs, "outputs"
        )

        self.model = self._get_model(model)
        self.task = AgentTask(
            user_prompt=task,
            expected_output=self.outputs,
        )
        self.max_var_repr_len = max_var_repr_len

        self.runs = []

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
    def last_run(self) -> AgentRun:
        """The last run.

        Raises:
            AttributeError: If the agent has not run yet.
        """
        if len(self.runs) == 0:
            msg = (
                "You have not run the agent yet. "
                "Please run the agent before accessing the last run."
            )
            raise AttributeError(msg)
        return self.runs[-1]

    def extract_starting_variables(
        self, *args: ParamType, **kwargs: ParamType
    ) -> dict[str, ParamType]:
        """Extract the starting variables from the arguments passed Agent.run.

        For now, we don't perform any validation check of any kind (apart from
        zip throwing an error if the lengths of the inputs and the arguments
        don't match).

        Args:
            args: The arguments.
            kwargs: The keyword arguments.

        Returns:
            The starting variables.
        """
        match self.inputs_type:
            case "none":
                return {}
            case "singleton":
                return {"input": args[0]}
            case "list":
                return dict(zip(self.inputs, args, strict=True))
            case "dict":
                return kwargs

    @property
    def variables(self) -> dict[str, AgentVariable]:
        """The variables of the agent."""
        return self.last_run.runtime.variables

    @property
    def state(self) -> AgentState:
        """The state of the agent."""
        return self.last_run.runtime.state

    @property
    def available_actions(self) -> list[Action]:
        """The actions available to the agent at the current step."""
        return self.last_run.runtime.available_actions

    @property
    def unavailable_actions(self) -> list[Action]:
        """The actions unavailable to the agent at the current step."""
        return self.last_run.runtime.unavailable_actions

    @property
    def current_prompt(self) -> Prompt:
        """The current prompt."""
        return self.last_run.ai_interface.prompt

    def _initialize_run(
        self, *args: ParamType, **kwargs: ParamType
    ) -> AgentRun:
        """Initialize a run.

        We separate this from the `run` method mostly for testing purposes.
        That way we can see how the agent is initialized without actually
        calling any API.

        Returns:
            The initialized run.

        Raises:
            ValueError: If the predefined inputs are None even though they
                should not be.
        """
        if self._inputs_are_predefined:
            starting_variables = self._predefined_inputs
            if starting_variables is None:
                msg = (
                    "You provided predefined inputs, but they are None. "
                    "This is a bug. Please report it."
                )
                raise ValueError(msg)
        else:
            starting_variables = self.extract_starting_variables(args, kwargs)

        # TODO(lemeb): Add Pydantic validation for the inputs
        # CTUS-50

        new_run = AgentRun(
            starting_variables=starting_variables,
            actions_as_list=self.actions,
            max_var_repr_len=self.max_var_repr_len,
            task=self.task,
            model=self.model,
        )
        self.runs.append(new_run)
        return new_run

    def run(self, *args: ParamType, **kwargs: ParamType) -> None:
        """Run the agent.

        Args:
            args: The arguments.
            kwargs: The keyword arguments.
        """
        new_run = self._initialize_run(*args, **kwargs)

        new_run.run()
