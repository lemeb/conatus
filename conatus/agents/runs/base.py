"""Base classes for the agent runs.

!!! warning "Not meant to be used directly"

    If you are an end-user, you should use the
    [`AgentRun`][conatus.agents.runs.default.AgentRun] class instead. This class
    is meant to be used by developers who want to create their own agent run
    classes.

This class defines the basic structure of an agent run. It is meant to be
subclassed by more specific agent run classes. As such, this specific class is
*extremely* flexible, defining only the most basic attributes of a run: the
task, the starting variables, the result of the run, and the writer, as well
as the AI interface classes.

# The `BaseAgentRun` 'contract'

If we use the design-by-contract approach, we can define the contract of the
`BaseAgentRun` class as follows:

* The agent run has a task to perform. It is stored in the [`task`
  ][conatus.agents.runs.base.BaseAgentRun.task] attribute, which is an instance
  of the [`AgentTask`][conatus.agents.task.AgentTask] class. The task is
  basically a user prompt, a list of actions, and the expected inputs and
  outputs of the task.

* The agent needs to implement a [`run`
  ][conatus.agents.runs.base.BaseAgentRun.run] method that performs the task
  and returns a [`RunResult`][conatus.agents.runs.base.RunResult] instance,
  which contains the raw result of the run and the recipe of the run.

* The agent needs to implement a [`write`
  ][conatus.agents.runs.base.BaseAgentRun.write] method that writes the result
  of the run to a file. In general, you will want to use the [`writer`
  ][conatus.agents.runs.base.BaseAgentRun.writer] attribute to write the result
  of the run to a file.

# Implementing `BaseAgentRun` in practice

At its most basic level, what's above is all you need to implement. The
[`BaseAgentRun`][conatus.agents.runs.base.BaseAgentRun] class is theoretically
agnostic about how you implement the `run` method.

In practice, however, you might want to architect your [`BaseAgentRun`
][conatus.agents.runs.base.BaseAgentRun] class as follows:

* The agent run has access to a [`runtime`
  ][conatus.agents.runs.base.BaseAgentRun.runtime] attribute, which is an
  instance of the [`Runtime`][conatus.runtime.runtime.Runtime] class.

* The agent run has also access to a [`ai_interfaces`
  ][conatus.agents.runs.base.BaseAgentRun.ai_interfaces] attribute, which is a
  dictionary of [`AIInterface`][conatus.agents.ai_interface.AIInterface]
  classes.

In the default implementations of [`BaseAgentRun`
][conatus.agents.runs.base.BaseAgentRun], the class is essentially a
coordinator between the runtime and the AI interfaces:

* The AI interfaces are used to interact with the LLMs, which returns
  instructions to execute.
* The runtime can then execute the instructions.
* At the end of the run, the runtime can return the result of the run, as well
  as the ledger of instructions executed, which is then used to create the
  recipe of the run.

This is illustrated in the following diagram:
[![Agent architecture](../../NarrativeSlides/NarrativeSlides.035.jpeg)
](../../NarrativeSlides/NarrativeSlides.035.jpeg)

# Using generic types

The [`BaseAgentRun`][conatus.agents.runs.base.BaseAgentRun] class is
covariant, meaning that the run class can be any subclass of [`Runtime`
][conatus.runtime.runtime.Runtime]. If you need to implement a subclass of
[`BaseAgentRun`][conatus.agents.runs.base.BaseAgentRun] that is generic, you can
use the [`BaseGenericAgentRun`][conatus.agents.runs.base.BaseGenericAgentRun]
class. This is not necessary, but it's useful if you rely heavily on
type-checkers.
"""

import sys
from abc import ABC, abstractmethod
from collections import OrderedDict
from dataclasses import dataclass
from typing import Generic, TypeVar

from conatus._types import ParamType
from conatus.agents.ai_interface import AIInterface
from conatus.agents.task import AgentTask
from conatus.io.file import FileWriter
from conatus.runtime.instruction import (
    RuntimeJSONInstruction,
    RuntimePythonInstruction,
)
from conatus.runtime.runtime import Runtime
from conatus.runtime.variable import RuntimeVariable
from conatus.tasks.config import ConsolidatedTaskConfig
from conatus.utils.errors import NoRunResultFoundError

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


@dataclass
class RunResult:
    """The result of a run of the agent."""

    raw_result: (
        dict[str, ParamType] | list[ParamType] | tuple[ParamType] | ParamType
    )
    """The raw result of the run.

    This is what gets returned from the [`run`
    ][conatus.agents.runs.base.BaseAgentRun.run] method.
    """

    recipe: list[RuntimeJSONInstruction | RuntimePythonInstruction]
    """The recipe of the run."""


class BaseAgentRun(ABC):
    """Abstract base class for the agent run."""

    # TASK

    task: AgentTask
    """The task of the agent."""

    # RUN CONFIGURATION

    run_config: ConsolidatedTaskConfig
    """The configuration of the runs of the agent.

    For more information, see [`ConsolidatedTaskConfig`
    ][conatus.tasks.config.ConsolidatedTaskConfig].
    """

    # RUNTIME

    runtime_cls: type[Runtime]
    """The class to use for the runtime of the agent."""

    runtime: Runtime
    """The runtime of the agent."""

    # RUN RESULT

    run_result: RunResult | None = None
    """The result of the run. Is `None` until the run is finished."""

    # WRITER

    writer: FileWriter
    """The writer to write results (or logs) to.

    For now, the writer is going to be a `FileWriter` instance, but we might
    support more writer types (e.g. database writers) in the future.
    """

    # AI INTERFACES

    ai_interfaces: dict[str, type[AIInterface]]
    """The AI interface classes of the agent.

    Note that this is a dictionary of classes, not instances. We will
    instantiate the classes when we need them. There will be potentially
    many instance of these classes over the lifetime of the agent run.

    In the case of a multi-agent system, this dictionary will contain the AI
    interfaces of the different sub-agents. (Think of a planning agent and an
    execution agent, for example: they might need different AI interfaces.)

    To override this attribute in a subclass, you can either:

    * Set the [`ai_interfaces`
      ][conatus.agents.runs.base.BaseAgentRun.ai_interfaces] attribute in the
      class definition. This is the easiest and most readable. It comes with
      a big downside, though: modifying the [`ai_interfaces`
      ][conatus.agents.runs.base.BaseAgentRun.ai_interfaces] attribute will
      modify it for all instances of the subclass. (See more about this
      [here](https://docs.astral.sh/ruff/rules/mutable-class-default/).) If you
      are confident that the [`ai_interfaces`
      ][conatus.agents.runs.base.BaseAgentRun.ai_interfaces] attribute will
      not change, you can set it in the class definition.

    * Override the [`get_ai_interfaces`
      ][conatus.agents.runs.base.BaseAgentRun.get_ai_interfaces] method in
      the subclass. By default, this method will be called by the constructor,
      and it will return the [`ai_interfaces`
      ][conatus.agents.runs.base.BaseAgentRun.ai_interfaces] attribute of the
      subclass. You can override this method to return a different dictionary
      of AI interfaces.
    """

    def get_ai_interfaces(self) -> dict[str, type[AIInterface]]:
        """Get the AI interfaces of the agent.

        This method is meant to be called during `__init__`, and is meant
        to return a fresh copy of the `ai_interfaces` attribute. This
        ensures that the attribute is not shared between instances.

        You should override this method in a subclass if you need to
        implement a more complex logic for the AI interfaces.

        Returns:
            The AI interfaces of the agent.
        """
        return self.ai_interfaces

    def __init__(
        self,
        task: AgentTask,
        starting_variables: (
            dict[str, ParamType] | OrderedDict[str, RuntimeVariable]
        ),
        *,
        config: ConsolidatedTaskConfig,
        ai_interfaces: dict[str, type[AIInterface]] | None = None,
    ) -> None:
        """Initialize the agent run.

        Args:
            task: The task of the agent.
            starting_variables: The starting variables of the agent.
            config: The configuration of the run.
            ai_interfaces: The AI interfaces of the agent. See
                [`ai_interfaces`
                ][conatus.agents.runs.base.BaseAgentRun.ai_interfaces]
                for more information.
        """
        _ = ai_interfaces
        self.writer = FileWriter()
        self.task = task
        self.run_config = config
        self.runtime = self.runtime_cls(
            starting_variables=starting_variables,
            actions=self.task.actions,
            config=config,
            expected_input_types=self.task.inputs,
        )
        self.ai_interfaces = (
            ai_interfaces
            if ai_interfaces is not None
            else self.get_ai_interfaces()
        )

    @abstractmethod
    def run(self) -> RunResult:
        """Run the agent.

        This method is meant to be overridden by subclasses.

        Returns:
            The result of the run.
        """
        raise NotImplementedError

    def run_and_save_result(self) -> RunResult:
        """Run the agent and save the result.

        Useful function if the underlying `run` method does not save the result
        to the `run_result` attribute (which it should do).

        Returns:
            The result of the run.
        """
        self.run_result = self.run()
        return self.run_result

    @property
    def result(
        self,
    ) -> dict[str, ParamType] | list[ParamType] | tuple[ParamType] | ParamType:
        """Get the result of the run.

        Returns:
            The result of the run.

        Raises:
            NoRunResultFoundError: If the agent did not properly prepare a
                result.
        """
        if self.run_result is None:
            msg = "The agent did not properly prepare a result."
            raise NoRunResultFoundError(msg)
        return self.run_result.raw_result

    @abstractmethod
    def write(self) -> None:
        """Write the result of the run to a file."""
        raise NotImplementedError


R = TypeVar("R", bound=Runtime)


class BaseGenericAgentRun(BaseAgentRun, ABC, Generic[R]):
    """Base agent run class with a generic run class.

    This is a convenience class to make type-checkers happy, but it is
    equivalent in functionality to the non-generic [`BaseAgentRun`
    ][conatus.agents.runs.base.BaseAgentRun].
    """

    runtime: R  # pyright: ignore[reportIncompatibleVariableOverride]
    """The runtime of the agent."""

    runtime_cls: type[R]  # pyright: ignore[reportIncompatibleVariableOverride]
    """The class to use for the runtime of the agent."""


class BaseStepByStepAgentRun(BaseAgentRun, ABC):
    """Abstract base class for the step-by-step agent run."""

    current_step: int
    """The current step of the agent."""

    running: bool
    """Whether the agent is still running.

    This is set to `True` when the agent is initialized, and set to `False`
    when the agent is finished.
    """

    @abstractmethod
    def run_step(self) -> None:
        """Run a step of the agent."""
        raise NotImplementedError

    def still_running(self) -> bool:
        """Check if the agent is still running.

        Returns `True` if the agent is still running, `False` otherwise.

        Feel free to override this method if you need to implement a more
        complex stopping condition.

        Returns:
            Whether the agent is still running.
        """
        return not self.running

    def before_first_step(self) -> None:
        """Run before the first step.

        This method is called before the first step of the agent.
        This is useful to setup the environment or perform a planning
        step.
        """

    def after_last_step(self) -> None:
        """Run after the last step.

        This method is called after the last step of the agent. This is useful
        to perform finalization tasks or cleanup, such as history editing.
        """

    @override
    def run(self) -> RunResult:
        """Run the agent.

        Returns:
            The result of the run.

        Raises:
            NoRunResultFoundError: If the agent did not properly prepare a
                result.
        """
        self.before_first_step()
        while self.still_running():
            self.run_step()
        self.after_last_step()
        if self.run_result is None:
            msg = "The agent did not properly prepare a result."
            raise NoRunResultFoundError(msg)
        return self.run_result

    def __init__(
        self,
        task: AgentTask,
        starting_variables: dict[str, ParamType],
        *,
        config: ConsolidatedTaskConfig,
        ai_interfaces: dict[str, type[AIInterface]] | None = None,
    ) -> None:
        """Initialize the agent run.

        Args:
            task: The task of the agent.
            starting_variables: The starting variables of the agent.
            config: The configuration of the run.
            ai_interfaces: The AI interfaces of the agent.
        """
        super().__init__(
            task=task,
            starting_variables=starting_variables,
            config=config,
            ai_interfaces=ai_interfaces,
        )
        self.current_step = 0
