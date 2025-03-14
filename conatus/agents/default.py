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

import sys
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, TypeAlias

from conatus._types import ParamType, TypeOfType
from conatus.actions.action import Action, ActionBlueprint
from conatus.agents.base import BaseGenericAgent
from conatus.agents.runs import AgentRun
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.open_ai import OpenAIModel
from conatus.runtime.state import RuntimeState
from conatus.runtime.variable import RuntimeVariable

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections import OrderedDict


# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53

RawAction: TypeAlias = Action | ActionBlueprint | Callable[..., ParamType]
"""A raw action that can be converted to an action."""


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
        model: str | OpenAIModel | None = None,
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
        | None = None,
        max_var_repr_len: int | None = None,
        model: str | OpenAIModel | None = None,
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
