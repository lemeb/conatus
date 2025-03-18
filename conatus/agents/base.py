"""Base abstract agent class.

!!! warning "Not meant to be used directly"

    If you are an end-user, you should use the [`Agent`
    ][conatus.agents.default.Agent] class instead. This class is
    meant for developers who want to create their own agent classes.

# The BaseAgent 'contract'

If we use the design-by-contract approach, we can define the contract of
the `BaseAgent` class as follows:

* The agent has a task to perform. It is stored in the [`task`
  ][conatus.agents.base.BaseAgent.task] attribute, which is an instance of
  the [`AgentTask`][conatus.agents.task.AgentTask] class. The task is
  basically a user prompt, a list of actions, and the expected inputs and
  outputs of the task.

* The agent can perform that task repeatedly. Each time it performs the
  task, it creates a new run. The runs are stored in the
  [`runs`][conatus.agents.base.BaseAgent.runs] attribute. Each run is an
  implementation of the [`BaseAgentRun`][conatus.agents.runs.base.BaseAgentRun]
  class. When the task is performed, the agent creates a new run, and
  modifies the [`running`][conatus.agents.base.BaseAgent.running] attribute to
  `True`. When the run is finished, the agent modifies the [`running`
  ][conatus.agents.base.BaseAgent.running] attribute to `False`.

* The `run` method is the main method of the agent. It takes the inputs to
  the task, and runs the agent with these inputs. It is the method that the
  user will call to perform the task. The outputs of `run` are the outputs of
  the task. The user should be able to use run as a black box, and pass an
  optional `write` keyword argument.

* The [`model`][conatus.agents.config.RunConfig.maybe_default_model] parameter
  in the constructor of the [`BaseAgent`][conatus.agents.base.BaseAgent] class
  is the default model to use for the agent. If the user passes a value for
  this parameter, you should assume that the user wants to use this model
  every time we call an LLM. You should strive to honor this behavior, since
  we assume that the behavior is intentional. (For instance, imagine that the
  user wants to test a model that was just released.)

And that's it! This is the contract of the `BaseAgent` class.

## Customization via [`BaseAgentRun`][conatus.agents.runs.base.BaseAgentRun]

Note that a lot of the customization of the agent is done through your choice
of the [`BaseAgentRun`][conatus.agents.runs.base.BaseAgentRun] class, and how
that is implemented.

In fact, in practice, your [`BaseAgent`][conatus.agents.base.BaseAgent]
implementation might be as simple as this:

```python
from conatus.agents.base import BaseAgent
from conatus.agents.runs import AgentRun as MyCustomAgentRun

class MyCustomAgent(BaseAgent):
    run_cls = MyCustomAgentRun
```

# What's provided in the `BaseAgent` class

The `BaseAgent` class provides the following niceties:

* During the initialization of the agent, it normalizes the actions. This
  means that users can pass normal functions, or action classes, or action
  instances, and we will convert them to action instances.
* During the initialization of the agent, it normalizes the inputs and
  outputs. Similarly, this means that users can write the initialization
  of the agent relatively liberally, and we have a variety of fallback
  methods to ensure that what's store in the agent class is always
  of the same format. We also make sure that the inputs and outputs are
  not part of the Conatus reserved names or Python's built-in names.
* Many properties and attributes such as [`inputs`
  ][conatus.agents.base.BaseAgent.inputs], [`outputs`
  ][conatus.agents.base.BaseAgent.outputs], etc., are provided to the user
  (or developer) to access or modify the state of the agent.
* The [`write_last_run`][conatus.agents.base.BaseAgent.write_last_run]
  method is provided to the user to write the last run to a file.
* The [`extract_starting_variables`
  ][conatus.agents.base.BaseAgent.extract_starting_variables] method is
  provided to the user to extract the starting variables from the inputs or
  the predefined inputs. It returns a dictionary of starting variables.
  You can also use the
  [`RuntimeState.process_unstructured_inputs_or_outputs`
  ][conatus.runtime.state.RuntimeState.process_unstructured_inputs_or_outputs]
  method to transform them into a dictionary of [`RuntimeVariable`
  ][conatus.runtime.state.RuntimeVariable] instances, but that is not necessary,
  since the default implementation of [`RuntimeState`
  ][conatus.runtime.state.RuntimeState] already does this when we creates
  it.
"""

import sys
from abc import ABC, abstractmethod
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import (
    TYPE_CHECKING,
    ClassVar,
    Generic,
    TypeAlias,
    TypeVar,
    cast,
)

from conatus._types import (
    ExpectedTaskInputType,
    ExpectedTaskOutputType,
    ParamType,
    SimpleDict,
    TypeOfType,
)
from conatus.actions.action import Action, ActionBlueprint
from conatus.actions.decorators import action
from conatus.actions.preloaded.standard_actions import terminate
from conatus.agents.ai_interfaces.base import BaseAIInterface
from conatus.agents.ai_interfaces.execution import ExecutionAIInterface
from conatus.agents.ai_interfaces.planning import PlanningAIInterface
from conatus.agents.runs.base import (
    BaseAgentRun,
    BaseGenericAgentRun,
)
from conatus.agents.task import AgentTask
from conatus.io.file import FileWriter, OutputType
from conatus.models.config import ModelConfig
from conatus.models.inputs_outputs.messages import ToolResponseAIMessage
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.inputs_outputs.tool_calls import ComputerUseAction
from conatus.models.open_ai import OpenAIModel
from conatus.recipes.recipe import Recipe
from conatus.runtime.runtime import Runtime
from conatus.runtime.state import RuntimeState, RuntimeStateStep
from conatus.runtime.variable import RuntimeVariable
from conatus.tasks.config import (
    ConsolidatedTaskConfig,
    TaskConfig,
)
from conatus.tasks.definition import TaskDefinition
from conatus.tasks.run import CompleteRunData, RunData
from conatus.utils.errors import (
    EmptyActionListError,
    WrongArgsToAgentRunError,
)
from conatus.utils.logger import logger

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from conatus.models.inputs_outputs.messages import AIMessage
    from conatus.utils.browser.simple import SimpleBrowser

# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53

RawAction: TypeAlias = Action | ActionBlueprint | Callable[..., ParamType]
"""A raw action that can be converted to an action."""


class BaseAgent(ABC):
    """Abstract agent class."""

    # TODO(lemeb): Add `write_last_run` method to write the last run to a file
    # CTUS-52

    task: AgentTask
    """The task to perform."""

    running: bool
    """Whether the agent is running or not."""

    # RUNS AND RUN CONFIGURATION

    run_cls: type[BaseAgentRun]
    """The class to use for the runs of the agent."""

    runs: list[BaseAgentRun]
    """The runs of the agent.

    The list is ordered from the first run to the last run.
    """

    run_config: ConsolidatedTaskConfig
    """Task-wide configuration parameters.

    For more information, see [`ConsolidatedTaskConfig`
    ][conatus.tasks.config.ConsolidatedTaskConfig].
    """

    @staticmethod
    def normalize_actions(
        maybe_actions: list[RawAction],
    ) -> list[Action]:
        """Normalize the values of the 'actions' parameter to a list of actions.

        Args:
            maybe_actions: The list of actions, or action-like objects that
                need to be cast to actions.

        Returns:
            The list of actions instances.
        """
        new_actions_list: list[Action] = []

        # We prepare the groundwork for the warning message in case at least
        # one action is not retrievable.
        at_least_one_not_retrievable = False
        msg = ""

        for i, maybe_action in enumerate(maybe_actions):
            # First, convert all the maybe_actions to actions
            new_action: Action
            is_action_instance = isinstance(maybe_action, Action)
            is_action_subclass = isinstance(maybe_action, type) and issubclass(
                maybe_action, Action
            )
            if (not is_action_instance) and (not is_action_subclass):
                maybe_action = cast("Callable[..., ParamType]", maybe_action)
                new_action = action(maybe_action)
            elif is_action_subclass:
                maybe_action = cast("ActionBlueprint", maybe_action)
                new_action = cast("Action", maybe_action(direct_execute=False))
            else:
                new_action = cast("Action", maybe_action)

            new_actions_list.append(new_action)

            new_msg = new_action.get_maybe_recipe_retrievability_warnings(
                i=i, with_first_message=(i == 0)
            )
            logger.debug(new_msg)
            msg += new_msg if new_msg is not None else ""
            at_least_one_not_retrievable = (
                True if new_msg is not None else at_least_one_not_retrievable
            )

        if at_least_one_not_retrievable:
            logger.warning(msg + "\n")

        # Add default actions
        return new_actions_list

    def __init__(
        self,
        task: str,
        actions: list[Action | ActionBlueprint | Callable[..., ParamType]],
        *,
        inputs: dict[str, TypeOfType]
        | list[TypeOfType]
        | TypeOfType
        | None = None,
        outputs: dict[str, TypeOfType]
        | list[TypeOfType]
        | TypeOfType
        | None = None,
        max_var_repr_len: int | None = None,
        model: str | OpenAIModel | None = None,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | None = None,
    ) -> None:
        """Initialize the abstract agent.

        For more information on how to initialize it, see the documentation of
        the [`Agent`][conatus.agents.default.Agent] class.

        Args:
            task: The task to perform.
            actions: The actions to perform.
            inputs: The inputs to the task. Can be a list of type hints, a
                dictionary of type hints, a single type hint,
                or None. If you don't provide any inputs, or pass None,
                you will not be able to pass any variables to the agent,
                or the recipe that you will generate from it.
                If you want to specify specific variables instead of type
                hints, you can use the `starting_variables` parameter instead.
            outputs: The expected output of the task. It should either be a
                dictionary of format {output_name: output_type}, a list of
                output types, a single output type, or None. If None,
                it will be up to the LLM to determine the expected output.
                If you want the agent to return `None`, you need to provide
                an empty list or dictionary.
            max_var_repr_len: The maximum length of the string
                representation of a variable, as it will be passed to the LLM.
            model: The default model to use for the agent. If the user passes
                a value for this parameter, it will be used as the default
                model for all the runs of the agent.
            starting_variables: The variables to start with. Can be a list of
                variables, or a dictionary of variables, or None. This
                parameter is mutually exclusive with the `inputs` parameter.
                We don't allow single values for the starting variables in order
                to reduce ambiguity (e.g. if you pass a list of two items,
                should we consider it as a single variable or as two variables?)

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
        normalized_actions = self.normalize_actions(actions)

        task_config_data: TaskConfig = {}
        if max_var_repr_len is not None:
            task_config_data["max_var_repr_len"] = max_var_repr_len
        if model is not None:
            task_config_data["preferred_model"] = model
        self.run_config = ConsolidatedTaskConfig(
            user_provided_config=TaskConfig(**task_config_data),
        )
        if inputs is not None and starting_variables is not None:
            msg = (
                "You provided both 'inputs' and 'starting_variables'. "
                "Please provide only one of them."
            )
            raise ValueError(msg)
        if starting_variables is not None:
            inputs_are_predefined = True
            predefined_inputs, _, inputs_type = (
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
            normalized_inputs, _, inputs_type = (
                RuntimeState.process_unstructured_inputs_or_outputs(
                    in_or_outputs=inputs,
                    kind_of_in_outputs="input_types",
                    max_var_repr_len=max_var_repr_len,
                )
            )
            inputs_are_predefined = False
            predefined_inputs = None
        normalized_outputs, _, outputs_type = (
            RuntimeState.process_unstructured_inputs_or_outputs(
                in_or_outputs=outputs,
                kind_of_in_outputs="output_types",
                max_var_repr_len=max_var_repr_len,
            )
        )
        normalized_actions.append(terminate(normalized_outputs))

        self.task = AgentTask(
            user_prompt=task,
            actions=normalized_actions,
            inputs=normalized_inputs,
            inputs_type=inputs_type,
            inputs_are_predefined=inputs_are_predefined,
            predefined_inputs=predefined_inputs,
            outputs=normalized_outputs,
            outputs_type=outputs_type,
        )

        self.runs = []
        self.running = False

    @abstractmethod
    def run(  # pragma: no cover
        self, *args: ParamType, write: bool | None = None, **kwargs: ParamType
    ) -> ParamType:
        """Run the agent.

        Args:
            args: The arguments.
            write: Whether to write the recipe during this run.
            kwargs: The keyword arguments.

        Returns:
            The results of the run.
        """
        # Reference implementation; you still must override this method
        starting_variables = (
            self.extract_starting_variables(*args, **kwargs)
            if not self.task.inputs_are_predefined
            else self.task.predefined_inputs
        )

        new_run = self.run_cls(
            starting_variables=starting_variables or {},
            task=self.task,
            config=self.run_config,
        )
        run_result = new_run.run()
        if write:
            new_run.write()

        return run_result.raw_result

    def __call__(
        self, *args: ParamType, write: bool | None = None, **kwargs: ParamType
    ) -> ParamType:
        """Convenience method to run the agent.

        Args:
            args: The arguments.
            write: Whether to write the recipe during this run.
            kwargs: The keyword arguments.

        Returns:
            The results of the run.
        """
        return self.run(*args, write=write, **kwargs)

    def run_and_write(self, *args: ParamType, **kwargs: ParamType) -> ParamType:
        """Run the agent and write the recipe.

        Args:
            args: The arguments.
            kwargs: The keyword arguments.

        Returns:
            The results of the run.
        """
        return self.run(*args, write=True, **kwargs)

    def write_last_run(self) -> None:
        """Write the last run to a file."""
        self.last_run.write()

    @property
    def last_run(self) -> BaseAgentRun:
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

    @property
    def actions(self) -> list[Action]:
        """The actions available to the agent to perform the task.

        Note that you cannot modify this attribute while the agent is running.
        """
        return self.task.actions

    @actions.setter
    def actions(
        self,
        actions: list[RawAction],  # pyright: ignore[reportPropertyTypeMismatch]
    ) -> None:
        """Set the actions available to the agent to perform the task.

        Args:
            actions: The actions to set.

        Raises:
            AttributeError: If the agent is running.
        """
        if self.running:
            msg = (
                "You cannot change the actions while the agent is running. "
                "Please wait for the agent to finish running before changing "
                "the actions."
            )
            raise AttributeError(msg)
        self.task.actions = self.normalize_actions(actions)

    @property
    def inputs(self) -> OrderedDict[str, TypeOfType]:
        """The inputs of the agent.

        Note that you cannot modify this attribute.
        """
        return self.task.inputs

    @inputs.setter
    def inputs(self, value: OrderedDict[str, TypeOfType]) -> None:
        _ = self, value
        msg = (
            "You cannot change the inputs. Please use the constructor instead."
        )
        raise AttributeError(msg)

    @property
    def inputs_type(self) -> ExpectedTaskInputType:
        """The type of the inputs of the agent.

        Note that you cannot modify this attribute.
        """
        return self.task.inputs_type

    @inputs_type.setter
    def inputs_type(self, value: ExpectedTaskInputType) -> None:
        _ = self, value
        msg = (
            "You cannot change the inputs type. "
            "Please use the constructor instead."
        )
        raise AttributeError(msg)

    @property
    def outputs(self) -> OrderedDict[str, TypeOfType]:
        """The outputs of the agent.

        Note that you cannot modify this attribute while the agent is running.
        """
        return self.task.outputs

    @outputs.setter
    def outputs(self, outputs: OrderedDict[str, TypeOfType]) -> None:
        if self.running:
            msg = (
                "You cannot change the outputs while the agent is running. "
                "Please wait for the agent to finish running before changing "
                "the outputs."
            )
            raise AttributeError(msg)
        self.task.outputs, _, self.task.outputs_type = (
            RuntimeState.process_unstructured_inputs_or_outputs(
                in_or_outputs=outputs,
                kind_of_in_outputs="output_types",
                max_var_repr_len=self.run_config.max_var_repr_len,
            )
        )

    @property
    def outputs_type(self) -> ExpectedTaskOutputType:
        """The type of the outputs of the agent.

        Note that you cannot modify this attribute.
        """
        return self.task.outputs_type

    @outputs_type.setter
    def outputs_type(self, value: ExpectedTaskOutputType) -> None:
        _ = self, value
        msg = (
            "You cannot change the outputs type. "
            "Please use the constructor instead."
        )
        raise AttributeError(msg)

    @property
    def starting_variables(self) -> dict[str, RuntimeVariable] | None:
        """The starting variables of the agent.

        If the inputs are not predefined, this is set to `None`.

        Note that you cannot modify this attribute.
        """
        return self.task.predefined_inputs

    def _extract_singleton_inputs(
        self, *args: ParamType, **kwargs: ParamType
    ) -> dict[str, ParamType]:
        """Extract the singleton inputs from the arguments passed Agent.run.

        See the documentation of [`Agent.extract_starting_variables`
        ][conatus.agents.default.Agent.extract_starting_variables]
        for more information.

        Args:
            args: The arguments.
            kwargs: The keyword arguments.

        Returns:
            The singleton inputs.

        Raises:
            WrongArgsToAgentRunError: If the arguments are not correct.
        """
        arg_key = next(iter(self.inputs.keys()))
        if (len(args) + len(kwargs)) > 1:
            msg = (
                "You provided more than one input, but the agent "
                "expects only one input. Please provide only one input."
            )
            raise WrongArgsToAgentRunError(msg)
        if len(args) > 0:
            return {arg_key: args[0]}
        if len(kwargs) > 0:
            if kwargs.keys() != self.inputs.keys():
                msg = (
                    "Your agent expects one input, "
                    f"whose auto-generated name is {arg_key}.\n"
                    "You provided an input with name"
                    f" {next(iter(kwargs.keys()))}.\n"
                    "Please provide the input with the correct name,"
                    " or just pass the input without the keyword."
                )
                raise WrongArgsToAgentRunError(msg)
            return kwargs
        msg = (
            "You provided no inputs, but the agent expects one input. "
            "Please provide the input."
        )
        raise WrongArgsToAgentRunError(msg)

    def extract_starting_variables(
        self, *args: ParamType, **kwargs: ParamType
    ) -> dict[str, ParamType]:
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
            args: The arguments.
            kwargs: The keyword arguments.

        Returns:
            The starting variables.

        Raises:
            WrongArgsToAgentRunError: If the arguments are not correct.
        """
        match self.inputs_type:
            case "none":
                if len(args) > 0 or len(kwargs) > 0:
                    msg = (
                        "You provided inputs, but the agent does not expect "
                        "any inputs. Please remove the inputs."
                    )
                    raise WrongArgsToAgentRunError(msg)
                return {}
            case "singleton":
                return self._extract_singleton_inputs(*args, **kwargs)
            case "list":
                if len(kwargs) > 0:
                    msg = (
                        "You provided keyword arguments, but the agent expects "
                        "a list of inputs. Please provide the inputs as a list."
                    )
                    raise WrongArgsToAgentRunError(msg)
                return dict(zip(self.inputs, args, strict=True))
            case _:  # Meaning "dict"
                if set(self.inputs.keys()) != set(kwargs.keys()):
                    msg = (
                        "The inputs you provided do not match the expected "
                        "inputs. Please provide the inputs with the"
                        " correct names.\n"
                        f"Expected inputs: {list(self.inputs.keys())}\n"
                        f"Provided inputs: {list(kwargs.keys())}"
                    )
                    raise WrongArgsToAgentRunError(msg)
                return kwargs


R = TypeVar("R", bound=BaseGenericAgentRun[Runtime])
"""Type variable for the agent run class.

This variable is used by [`BaseGenericAgent`
][conatus.agents.base.BaseGenericAgent].
"""


class BaseGenericAgent(BaseAgent, ABC, Generic[R]):
    """Base agent class with a generic run class.

    This is a convenience class to make type-checkers happy, but it is
    equivalent in functionality to the non-generic [`BaseAgent`
    ][conatus.agents.base.BaseAgent].
    """

    run_cls: type[R]  # pyright: ignore[reportIncompatibleVariableOverride]
    """The class to use for the runs of the agent."""

    @property
    @override
    def last_run(self) -> R:
        """The last run."""
        return cast("R", super().last_run)


def initialize_ai_interfaces_dictionary(
    default: dict[str, type[BaseAIInterface]] | None = None,
) -> dict[str, type[BaseAIInterface]]:
    """Get the AI interfaces.

    This is a helper function to make the `ai_interfaces` field of the
    [`BBaseAgent`][conatus.agents.base.BBaseAgent] class compatible with
    the `default_factory` argument of the `field` function.

    Feel free to use this function in your own classes; that way, you ensure
    that the `ai_interfaces` attribute of your class is always a dictionary,
    and that the underlying dictionary is not shared across instances of
    the same class.

    XXXX Example

    Args:
        default: The default AI interfaces.

    Returns:
        The AI interfaces.
    """
    return default or {}


# TODO(lemeb): Add more flexibility to pass a 'FileWriter'
# CTUS-68


@dataclass
class BBaseAgent(ABC):
    """Abstract agent class."""

    definition: TaskDefinition
    config: ConsolidatedTaskConfig
    mock_responses: list[AIResponse] | None = None
    ai_interfaces: dict[str, type[BaseAIInterface]] = field(
        default_factory=lambda: initialize_ai_interfaces_dictionary()
    )
    file_writer: FileWriter = field(default_factory=FileWriter)
    previous_runs: list[RunData] = field(default_factory=list)
    model_config: ModelConfig | SimpleDict | None = None
    cost: float = 0.0

    def filter_output_variables(
        self, state: RuntimeState
    ) -> dict[str, RuntimeVariable]:
        """Filter the output variables.

        At the end of a run, the state should contain the output variables.
        This method allows to return a dictionary with only the output
        variables.

        Args:
            state: The state of the agent.

        Returns:
            The filtered output variables.

        Raises:
            ValueError: If the state does not contain one of the output
                variables.
        """
        candidate_output_variables = {
            k: v
            for k, v in state.variables.items()
            if k in self.definition.outputs
        }
        missing_output_variables = set(self.definition.outputs) - set(
            candidate_output_variables
        )
        if missing_output_variables:
            msg = (
                "The state does not contain the following output variables: "
                f"{missing_output_variables}"
            )
            raise ValueError(msg)
        return candidate_output_variables

    @abstractmethod
    def run(
        self, state: RuntimeState, runtime: Runtime, run_writer: FileWriter
    ) -> CompleteRunData:
        """Run the agent.

        Args:
            state: The state of the agent.
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The data of the run.
        """


@dataclass
class DefaultAgent(BBaseAgent):
    """Default agent."""

    ai_interfaces: ClassVar[dict[str, type[BaseAIInterface]]] = {  # type: ignore[misc] # pyright: ignore[reportIncompatibleVariableOverride]
        "planning": PlanningAIInterface,
        "execution": ExecutionAIInterface,
    }
    cost: float = 0.0

    @override
    def run(
        self, state: RuntimeState, runtime: Runtime, run_writer: FileWriter
    ) -> CompleteRunData:
        """Run the agent.

        Args:
            state: The state of the agent.
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The data of the run.
        """
        planning_ai_interface = self.ai_interfaces["planning"](
            runtime=runtime,
            task_definition=self.definition,
            task_config=self.config,
            model_config={"stdout_mode": "preview", "model_name": "o3-mini"},
            run_writer=run_writer,
        )
        instructions_ai_response = planning_ai_interface.run()
        run_writer.write(
            data=instructions_ai_response.to_markdown(),
            file_name="planning_ai_interaction.txt",
            output_type=OutputType.LOG,
        )
        if instructions_ai_response.cost != -1:
            self.cost += instructions_ai_response.cost
        i = 0
        max_turns = self.config.max_turns
        previous_messages: list[AIMessage] = []
        while (not runtime.is_terminated) and (i < max_turns):
            cu_var, _ = runtime.filter_computer_use_environment_vars()
            if cu_var:
                use_computer_use_mode = True
            else:
                use_computer_use_mode = False
                previous_messages = []
            execution_ai_interface = self.ai_interfaces["execution"](
                runtime=runtime,
                task_definition=self.definition,
                task_config=self.config,
                instructions=instructions_ai_response.message_received.all_text,
                model_config={
                    "stdout_mode": "preview",
                    "truncation": "auto",
                },
                computer_use_mode=use_computer_use_mode,
                previous_messages=previous_messages,
                run_writer=run_writer,
            )
            execution_ai_response = execution_ai_interface.run()
            run_writer.write(
                data=execution_ai_response.to_markdown(),
                file_name=f"execution_ai_interaction_{i}.txt",
                output_type=OutputType.LOG,
            )
            if execution_ai_response.cost != -1:
                self.cost += execution_ai_response.cost
            if execution_ai_response.message_received.all_text:
                logger.info(
                    "Message received: %s",
                    execution_ai_response.message_received.all_text,
                )
            if execution_ai_response.code_snippets:
                logger.info(
                    "Code snippets: %s",
                    execution_ai_response.code_snippets,
                )
            if execution_ai_response.tool_calls:
                logger.info(
                    "Tool calls: %s",
                    ", ".join(
                        f"{tool_call.name}: {tool_call.arguments_as_str}"
                        for tool_call in execution_ai_response.tool_calls
                    ),
                )
            _, _ = runtime.run(
                execution_ai_response.code_snippets,
                execution_ai_response.tool_calls,
            )
            # Convo history handling
            if use_computer_use_mode and cu_var:
                browser = cast("SimpleBrowser", cu_var.value)
                previous_messages.append(execution_ai_response.message_received)
                previous_messages.extend(
                    ToolResponseAIMessage(
                        content=browser.llm_image_repr()[1],
                        tool_call_id=tool_call.call_id,
                        for_computer_use=True,
                    )
                    for tool_call in execution_ai_response.tool_calls
                    if isinstance(tool_call, ComputerUseAction)
                )

            i += 1
        results = self.filter_output_variables(runtime.state)
        complete_run_data = CompleteRunData(
            result=results,
            recipe=Recipe(
                steps=list[RuntimeStateStep](runtime.state.steps.values()),
                actions=runtime.actions,
            ),
            complete=True,
            cost=self.cost,
        )
        recipe_code = complete_run_data.recipe.to_code(self.definition)
        if recipe_code is None:
            return complete_run_data
        run_writer.write(
            data=recipe_code,
            file_name="recipe.py",
            output_type=OutputType.OUT,
        )
        return complete_run_data


class MockAgent(BBaseAgent):
    """Mock agent."""

    @override
    def run(
        self, state: RuntimeState, runtime: Runtime, run_writer: FileWriter
    ) -> CompleteRunData:
        """Run the agent.

        Args:
            state: The state of the agent.
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The data of the run.

        Raises:
            ValueError: If the mock responses are not set.
        """
        _ = run_writer
        if self.mock_responses is None:
            msg = "Mock responses are not set"
            raise ValueError(msg)
        for mock_response in self.mock_responses:
            _, _ = runtime.run(
                mock_response.code_snippets, mock_response.tool_calls
            )
        results = self.filter_output_variables(runtime.state)
        return CompleteRunData(
            result=results,
            recipe=Recipe(
                steps=list[RuntimeStateStep](runtime.state.steps.values())
            ),
        )
