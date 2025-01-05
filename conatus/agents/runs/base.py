"""Base classes for the agent runs."""

from abc import ABC, abstractmethod
from collections import OrderedDict
from dataclasses import dataclass
from typing import Generic, TypeVar, override

from conatus.actions.utils.type_hint_handling import ParamType
from conatus.agents.runs.config import RunConfig
from conatus.agents.runtime import AgentRuntime
from conatus.agents.state import (
    AgentInstruction,
    AgentVariable,
)
from conatus.agents.task import AgentTask
from conatus.io.file import FileWriter
from conatus.utils.errors import NoRunResultFoundError


@dataclass
class RunResult:
    """The result of a run of the agent."""

    raw_result: (
        dict[str, ParamType] | list[ParamType] | tuple[ParamType] | ParamType
    )
    """The raw result of the run.

    This is what gets returned from the
    [`run`][conatus.agents.runs.base.BaseAgentRun.run]
    method.
    """

    recipe: list[AgentInstruction]
    """The recipe of the run."""


class BaseAgentRun(ABC):
    """Abstract base class for the agent run.

    !!! warning "Not meant to be used directly"

        If you are an end-user, you should use the
        [`AgentRun`][conatus.agents.runs.default.AgentRun] class instead. This
        class is meant for developers who want to create their own agent run
        classes.

    This class defines the basic structure of an agent run. It is meant to be
    subclassed by more specific agent run classes. As such, this specific class
    is *extremely* flexible, defining only the most basic attributes of a run:
    the task, the starting variables, the result of the run, and the writer.

    # The `BaseAgentRun` 'contract'

    If we use the design-by-contract approach, we can define the contract of
    the `BaseAgentRun` class as follows:

    * The agent run has a task to perform. It is stored in the
      [`task`][conatus.agents.runs.base.BaseAgentRun.task] attribute,
      which is an instance of the [`AgentTask`][conatus.agents.task.AgentTask]
      class. The task is basically a user prompt, a list of actions, and the
      expected inputs and outputs of the task.

    """

    task: AgentTask
    """The task of the agent."""

    writer: FileWriter
    """The writer to write results (or logs) to.

    For now, the writer is going to be a `FileWriter` instance, but we might
    support more writer types (e.g. database writers) in the future.
    """

    run_config: RunConfig
    """The configuration of the runs of the agent."""

    run_result: RunResult | None = None
    """The result of the run. Is `None` until the run is finished."""

    runtime_cls: type[AgentRuntime]
    """The class to use for the runtime of the agent."""

    runtime: AgentRuntime
    """The runtime of the agent."""

    # ai_interfaces: dict[str, AIInterface] # noqa: ERA001
    """The AI interfaces of the agent.

    In the case of a multi-agent system, this dictionary will contain the AI
    interfaces of the different sub-agents. (Think of a planning agent and an
    execution agent, for example: they might need different AI interfaces.)
    """

    # fallback_ai_interface_cls: type[BaseAIInterface] # noqa: ERA001
    """The fallback AI interface class.

    This class is used to create the fallback AI interface when no AI
    interfaces are provided in the constructor.

    Subclasses *must* override this attribute with the appropriate AI interface
    class.
    """

    def __init__(
        self,
        task: AgentTask,
        starting_variables: (
            dict[str, ParamType] | OrderedDict[str, AgentVariable]
        ),
        config: RunConfig,
        # ai_interfaces: dict[str, AIInterface] | None = None, # noqa: ERA001
    ) -> None:
        """Initialize the agent run.

        Args:
            task: The task of the agent.
            starting_variables: The starting variables of the agent.
            config: The configuration of the run.
        """
        self.writer = FileWriter()
        self.task = task
        self.run_config = config
        self.runtime = self.runtime_cls(
            starting_variables=starting_variables,
            actions=self.task.actions,
            config=config,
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


R = TypeVar("R", bound=AgentRuntime)


class BaseGenericAgentRun(BaseAgentRun, Generic[R]):
    """Base agent run class with a generic run class.

    This is a convenience class to make type-checkers happy, but it is
    equivalent in functionality to the non-generic
    [`BaseAgentRun`][conatus.agents.runs.base.BaseAgentRun].
    """

    runtime: R  # pyright: ignore[reportIncompatibleVariableOverride]
    """The runtime of the agent."""

    runtime_cls: type[R]  # pyright: ignore[reportIncompatibleVariableOverride]
    """The class to use for the runtime of the agent."""


class BaseStepByStepAgentRun(BaseAgentRun, ABC):
    """Abstract base class for the step-by-step agent run."""

    current_step: int
    running: bool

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
        config: RunConfig,
    ) -> None:
        """Initialize the agent run.

        Args:
            task: The task of the agent.
            starting_variables: The starting variables of the agent.
            config: The configuration of the run.
        """
        super().__init__(
            task=task,
            starting_variables=starting_variables,
            config=config,
        )
        self.current_step = 0
