"""Default Agent class.

This is the main class that you will use to run the agent, and to access
the results of the runs.

# Examples

```python
from conatus.actions.preloaded.html_actions import (
    get_attributes_from_list,
    html_find_all,
    get_html_from_url,
)
from conatus import Agent

agent = Agent(
    task="Give me the headlines on Hacker News",
    actions=[
        get_html_from_url,
        html_find_all,
        get_attributes_from_list,
    ],
    starting_variables={"url": "https://news.ycombinator.com"},
    outputs={"all_links": list[str]},
)
# Now you can run the agent with inputs
# result = agent.run()
```
"""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from collections import OrderedDict
from typing import TYPE_CHECKING, Any, Generic, TypeVar, cast

from conatus._types import CTUS_NOT_GIVEN, NotGiven
from conatus.actions.action import Action, ActionBlueprint
from conatus.actions.decorators import action
from conatus.actions.preloaded.standard_actions import terminate
from conatus.agents.runs import AgentRun
from conatus.agents.runs.base import BaseGenericAgentRun
from conatus.agents.task import AgentTask
from conatus.runtime.runtime import Runtime
from conatus.runtime.state import RuntimeState
from conatus.tasks.config import ConsolidatedTaskConfig, TaskConfig
from conatus.utils.errors import EmptyActionListError, WrongArgsToAgentRunError
from conatus.utils.logger import logger

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53
if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections.abc import Callable, Sequence

    from conatus._types import (
        ExpectedTaskInputType,
        ExpectedTaskOutputType,
        ParamType,
        RawAction,
        TypeOfType,
    )
    from conatus.agents.runs.base import BaseAgentRun
    from conatus.models.base import BaseAIModel
    from conatus.models.inputs_outputs.prompt import AIPrompt
    from conatus.runtime.variable import RuntimeVariable

# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53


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
        | NotGiven
        | None = CTUS_NOT_GIVEN,
        max_var_repr_len: int | None = None,
        model: str | BaseAIModel | None = None,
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
        normalized_actions = self.normalize_actions(list(actions))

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
        if outputs == CTUS_NOT_GIVEN:
            outputs = Any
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
][conatus.agents.default.BaseGenericAgent].
"""


class BaseGenericAgent(BaseAgent, ABC, Generic[R]):
    """Base agent class with a generic run class.

    This is a convenience class to make type-checkers happy, but it is
    equivalent in functionality to the non-generic [`BaseAgent`
    ][conatus.agents.default.BaseAgent].
    """

    run_cls: type[R]  # pyright: ignore[reportIncompatibleVariableOverride]
    """The class to use for the runs of the agent."""

    @property
    @override
    def last_run(self) -> R:
        """The last run."""
        return cast("R", super().last_run)


class Agent(BaseGenericAgent[AgentRun]):
    """The default Agent implementation."""

    running: bool
    run_cls: type[AgentRun] = AgentRun

    def __init__(
        self,
        task: str,
        actions: Sequence[Action | ActionBlueprint | Callable[..., ParamType]],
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
        model: str | BaseAIModel | None = None,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | None = None,
    ) -> None:
        """Initialize the agent.

        # Initializing the agent

        You need to always pass two things to the agent:

        1. A task.
        2. A list of actions.

        You can also specify the inputs and outputs of the agents, so you can
        have guarantees about what the agent will have access to, and what the
        agent will return. Of course, what is true for the agent will also be
        true for the recipes that the agent will write:

        ## Inputs

        You can specify inputs in two ways:

        * As type hints in the [`inputs`][conatus.agents.default.Agent.inputs]
          parameter. This is equivalent to writing the signature of a function.
          If you do this, you will need to pass these inputs in the
          [`Agent.run`][conatus.agents.default.Agent.run] method.
        * As variables in the [`starting_variables`
          ][conatus.agents.default.Agent.starting_variables] parameter. In
          this case, you will have to run [`Agent.run`
          ][conatus.agents.default.Agent.run] without any arguments. We will
          extract the type hints from these variables.

        Note that the two parameters are mutually exclusive. If you provide
        both, we will raise an error. In general, []`inputs` is better when you
        want to write recipes, while `starting_variables` is better when you
        just want to run the agent without thinking about repeatability.

        ## Outputs

        You can specify outputs through the [`outputs`
        ][conatus.agents.default.Agent.outputs] parameter. If you don't
        provide any outputs, we will let the LLM determine the outputs. If you
        want the agent to return `None`, you need to provide an empty list or
        dictionary.

        ## Examples

        ### With `inputs` and `outputs` as type hints

        ```python
        from conatus.actions.preloaded.html_actions import (
            get_attributes_from_list,
            html_find_all,
            get_html_from_url,
        )
        from conatus.agents import Agent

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

        ### With `starting_variables` and `outputs` as type hints

        ```python
        from conatus.actions.preloaded.html_actions import (
            get_attributes_from_list,
            html_find_all,
            get_html_from_url,
        )
        from conatus.agents import Agent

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
            model: The model to use for the agent.
            starting_variables: The variables to start with. Can be a list of
                variables, or a dictionary of variables, or None. This
                parameter is mutually exclusive with the `inputs` parameter.
                We don't allow single values for the starting variables in order
                to reduce ambiguity (e.g. if you pass a list of two items,
                should we consider it as a single variable or as two variables?)

        !!! note "Possible errors at initialization"

            These are the errors that you might encounter at initialization:

            - `EmptyActionListError`: If the list of actions is empty.
            - `ValueError`: If both `inputs` and `starting_variables` are
                provided.
        """
        super().__init__(
            task=task,
            actions=list(actions),
            inputs=inputs,
            outputs=outputs,
            starting_variables=starting_variables,
            max_var_repr_len=max_var_repr_len,
            model=model,
        )

    @property
    def variables(self) -> dict[str, RuntimeVariable]:
        """The variables of the agent."""
        return self.last_run.runtime.variables

    @property
    def state(self) -> RuntimeState:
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
    def current_prompt(self) -> AIPrompt:
        """The current prompt."""
        return self.last_run.ai_interface.prompt

    def _initialize_run(
        self, *args: ParamType, **kwargs: ParamType
    ) -> AgentRun:
        """Initialize a run.

        We separate this from the `run` method mostly for testing purposes.
        That way we can see how the agent is initialized without actually
        calling any API.

        Note that you do not need to add the result of this method to the
        [`runs`][conatus.agents.base.BaseAgent.runs] attribute. This method
        does it for you.

        Returns:
            The initialized run.

        Raises:
            ValueError: If the predefined inputs are None even though they
                should not be.
        """
        starting_variables: (
            dict[str, ParamType] | OrderedDict[str, RuntimeVariable] | None
        )
        if self.task.inputs_are_predefined:
            starting_variables = self.task.predefined_inputs
            if starting_variables is None:
                msg = (
                    "You provided predefined inputs, but they are None. "
                    "This is a bug. Please report it."
                )
                raise ValueError(msg)
        else:
            starting_variables = self.extract_starting_variables(
                *args, **kwargs
            )

        # TODO(lemeb): Add Pydantic validation for the inputs
        # CTUS-50

        new_run = self.run_cls(
            task=self.task,
            starting_variables=starting_variables,
            config=self.run_config,
        )
        self.runs.append(new_run)
        return new_run

    @override
    def run(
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
        _ = write
        self.running = True
        new_run = self._initialize_run(*args, **kwargs)

        run_result = new_run.run()
        self.running = False
        return run_result.raw_result


class StrictlyTypedAgent(Agent):
    """An agent that is strictly typed.

    This is accomplished by only passing `Action` and `ActionBlueprint`
    objects to the agent, so that we can avoid a type declaration that
    contains a `Callable` type, which inevitably will have `Any` as a
    parameter.

    This is mostly for internal use.
    """

    def __init__(
        self,
        task: str,
        actions: Sequence[Action | ActionBlueprint],
        *,
        inputs: dict[str, TypeOfType]
        | list[TypeOfType]
        | TypeOfType
        | None = None,
        outputs: dict[str, TypeOfType]
        | list[TypeOfType]
        | TypeOfType
        | NotGiven
        | None = CTUS_NOT_GIVEN,
        max_var_repr_len: int | None = None,
        model: str | BaseAIModel | None = None,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | None = None,
    ) -> None:
        """Initialize the agent.

        The difference with the `Agent` class is that this class only accepts
        `Action` and `ActionBlueprint` objects, so that we can avoid a type
        declaration that contains a `Callable` type, which inevitably will
        have `Any` as a parameter.

        Args:
            task: The task to perform.
            actions: The actions to perform.
            inputs: The inputs to the task.
            outputs: The expected output of the task.
            max_var_repr_len: The maximum length of the string
                representation of a variable, as it will be passed to the LLM.
            model: The model to use for the agent.
            starting_variables: The variables to start with.
        """
        super().__init__(
            task=task,
            actions=actions,
            inputs=inputs,
            outputs=outputs,
            max_var_repr_len=max_var_repr_len,
            model=model,
            starting_variables=starting_variables,
        )
