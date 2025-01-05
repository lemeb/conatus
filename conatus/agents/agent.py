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

Or, to put it visually (click to expand):

[![Agent architecture](../NarrativeSlides/NarrativeSlides.035.jpeg)
](../NarrativeSlides/NarrativeSlides.035.jpeg)
"""

from abc import ABC, abstractmethod
from collections import OrderedDict
from collections.abc import Callable
from typing import cast

from conatus.actions.action import Action, ActionBlueprint, action
from conatus.actions.preloaded.standard_actions import terminate
from conatus.actions.utils.type_hint_handling import ParamType, TypeOfType
from conatus.agents.models.open_ai import DEFAULT_OPENAI_MODEL, OpenAIModel
from conatus.agents.prompt import Prompt
from conatus.agents.run import AgentRun
from conatus.agents.state import AgentState, AgentVariable
from conatus.agents.task import AgentTask
from conatus.agents.types import ExpectedInputType, ExpectedOutputType
from conatus.utils.errors import (
    EmptyActionListError,
    WrongArgsToAgentRunError,
)
from conatus.utils.logger import logger

type RawAction = Action | ActionBlueprint | Callable[..., ParamType]
"""A raw action that can be converted to an action."""


class BaseAgent(ABC):
    """Abstract agent class.

    !!! warning "Not meant to be used directly"

        If you are an end-user, you should use the
        [`Agent`][conatus.agents.agent.Agent] class instead. This class is
        meant for developers who want to create their own agent classes.

    # The BaseAgent 'contract'

    If we use the design-by-contract approach, we can define the contract of
    the `BaseAgent` class as follows:

    * The agent has a task to perform. It is stored in the
       [`task`][conatus.agents.agent.BaseAgent.task] attribute,
       which is an instance of the [`AgentTask`][conatus.agents.task.AgentTask]
       class. The task is basically a user prompt, a list of actions, and the
       expected inputs and outputs of the task.

    * The agent can perform that task repeatedly. Each time it performs the
        task, it creates a new run. The runs are stored in the
        [`runs`][conatus.agents.agent.BaseAgent.runs] attribute. Each run is an
        implementation of the [`BaseAgentRun`][conatus.agents.run.BaseAgentRun]
        class. When the task is performed, the agent creates a new run, and
        modifies the [`running`][conatus.agents.agent.BaseAgent.running]
        attribute to `True`. When the run is finished, the agent modifies the
        [`running`][conatus.agents.agent.BaseAgent.running] attribute to
        `False`.

    * The [`run`](conatus.agents.agent.BaseAgent.run) method is the main method
        of the agent. It takes the inputs to the task, and runs the agent with
        these inputs. It is the method that the user will call to perform the
        task. The outputs of [`run`](conatus.agents.agent.BaseAgent.run) are the
        outputs of the task. The user should be able to use run as a black box.

    And that's it! This is the contract of the `BaseAgent` class.

    ## Customization via [`BaseAgentRun`][conatus.agents.run.BaseAgentRun]

    Note that a
    lot of the customization of the agent is done through your choice of the
    [`BaseAgentRun`][conatus.agents.run.BaseAgentRun] class, and how that
    is implemented.

    In fact, in practice, your [`BaseAgent`][conatus.agents.agent.BaseAgent]
    implementation might be as simple as this:

    ```python
    from conatus.agents.agent import BaseAgent
    from conatus.agents.run import AgentRun as MyCustomAgentRun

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
      of the same format.
    * Many properties and attributes such as
      [`inputs`][conatus.agents.agent.BaseAgent.inputs],
      [`outputs`][conatus.agents.agent.BaseAgent.outputs],
      etc., are provided to the user (or developer) to access or modify
      the state of the agent.
    """

    # TODO(lemeb): Add `write_last_run` method to write the last run to a file
    # CTUS-52

    task: AgentTask
    """The task to perform."""

    running: bool
    """Whether the agent is running or not."""

    # RUNS AND RUN CONFIGURATION

    run_cls: type[AgentRun] = AgentRun
    """The class to use for the runs of the agent."""

    runs: list[AgentRun]
    """The runs of the agent.

    The list is ordered from the first run to the last run.
    """

    max_var_repr_len: int | None
    """The maximum length of the string representation of a variable."""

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
                return OpenAIModel(DEFAULT_OPENAI_MODEL)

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
        the [`Agent`][conatus.agents.agent.Agent] class.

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

        if inputs is not None and starting_variables is not None:
            msg = (
                "You provided both 'inputs' and 'starting_variables'. "
                "Please provide only one of them."
            )
            raise ValueError(msg)
        if starting_variables is not None:
            inputs_are_predefined = True
            predefined_inputs, _, inputs_type = (
                AgentState.process_unstructured_inputs_or_outputs(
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
                AgentState.process_unstructured_inputs_or_outputs(
                    in_or_outputs=inputs,
                    kind_of_in_outputs="input_types",
                    max_var_repr_len=max_var_repr_len,
                )
            )
            inputs_are_predefined = False
            predefined_inputs = None
        normalized_outputs, _, outputs_type = (
            AgentState.process_unstructured_inputs_or_outputs(
                in_or_outputs=outputs,
                kind_of_in_outputs="output_types",
                max_var_repr_len=max_var_repr_len,
            )
        )
        normalized_actions.append(terminate(normalized_outputs))

        self.model = self._get_model(model)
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
        self.max_var_repr_len = max_var_repr_len

        self.runs = []
        self.running = False

    @abstractmethod
    def run(self, *args: ParamType, **kwargs: ParamType) -> ParamType:
        """Run the agent.

        Args:
            args: The arguments.
            kwargs: The keyword arguments.

        Returns:
            The results of the run.
        """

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

    @property
    def actions(self) -> list[Action]:
        """The actions available to the agent to perform the task.

        Note that you cannot modify this attribute while the agent is running.
        """
        return self.task.actions

    @actions.setter
    def actions(self, actions: list[RawAction]) -> None:  # pyright: ignore[reportPropertyTypeMismatch]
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
            "You cannot change the inputs. "
            "Please use the constructor instead."
        )
        raise AttributeError(msg)

    @property
    def inputs_type(self) -> ExpectedInputType:
        """The type of the inputs of the agent.

        Note that you cannot modify this attribute.
        """
        return self.task.inputs_type

    @inputs_type.setter
    def inputs_type(self, value: ExpectedInputType) -> None:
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
            AgentState.process_unstructured_inputs_or_outputs(
                in_or_outputs=outputs,
                kind_of_in_outputs="output_types",
                max_var_repr_len=self.max_var_repr_len,
            )
        )

    @property
    def outputs_type(self) -> ExpectedOutputType:
        """The type of the outputs of the agent.

        Note that you cannot modify this attribute.
        """
        return self.task.outputs_type

    @outputs_type.setter
    def outputs_type(self, value: ExpectedOutputType) -> None:
        _ = self, value
        msg = (
            "You cannot change the outputs type. "
            "Please use the constructor instead."
        )
        raise AttributeError(msg)

    def _extract_singleton_inputs(
        self, *args: ParamType, **kwargs: ParamType
    ) -> dict[str, ParamType]:
        """Extract the singleton inputs from the arguments passed Agent.run.

        See the documentation of
        [`Agent.extract_starting_variables`][conatus.agents.agent.Agent.extract_starting_variables]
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
            case "dict":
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


class Agent(BaseAgent):
    """The default Agent implementation.

    This is the main class that you will use to run the agent, and to access
    the results of the runs.

    # Examples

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
    # Now you can run the agent with inputs
    # result = agent.run(url="https://example.com")
    ```
    """

    running: bool
    run_cls: type[AgentRun] = AgentRun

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
            [`Agent.run`][conatus.agents.agent.Agent.run]
            method.
        * As variables in the `starting_variables` parameter. In this case, you
            will have to run
            [`Agent.run`][conatus.agents.agent.Agent.run]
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

        !!! warning "Possible errors"

            - `EmptyActionListError`: If the list of actions is empty.
            - `ValueError`: If both `inputs` and `starting_variables` are
                provided.
        """
        super().__init__(
            task=task,
            actions=actions,
            inputs=inputs,
            outputs=outputs,
            starting_variables=starting_variables,
            max_var_repr_len=max_var_repr_len,
            model=model,
        )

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

        Note that you do not need to add the result of this method to the
        [`runs`][conatus.agents.agent.BaseAgent.runs] attribute.
        This method does it for you.

        Returns:
            The initialized run.

        Raises:
            ValueError: If the predefined inputs are None even though they
                should not be.
        """
        starting_variables: (
            dict[str, ParamType] | OrderedDict[str, AgentVariable] | None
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

        new_run = AgentRun(
            starting_variables=starting_variables,
            actions_as_list=self.actions,
            max_var_repr_len=self.max_var_repr_len,
            task=self.task,
            model=self.model,
        )
        self.runs.append(new_run)
        return new_run

    def run(self, *args: ParamType, **kwargs: ParamType) -> ParamType:
        """Run the agent.

        Args:
            args: The arguments.
            kwargs: The keyword arguments.

        Returns:
            The results of the run.
        """
        self.running = True
        new_run = self._initialize_run(*args, **kwargs)

        new_run.run()
        self.running = False
        return 0
