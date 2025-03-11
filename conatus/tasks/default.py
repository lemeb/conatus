"""Default [`Task`][conatus.tasks.default.Task] implementation."""
# pyright: reportIncompatibleVariableOverride=false

import sys

from conatus.agents.base import (
    BBaseAgent,
    DefaultAgent,
    MockAgent,
)
from conatus.io.file import FileWriter
from conatus.runtime.runtime import Runtime
from conatus.runtime.state import RuntimeState
from conatus.tasks.base import BaseTask, Ps, R, StrictlyTypedBaseTask
from conatus.tasks.run import CompleteRunData

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


class Task(BaseTask[R, Ps]):
    """Default [`Task`][conatus.tasks.default.Task] implementation."""

    agent_cls: type[DefaultAgent] = DefaultAgent

    agent: DefaultAgent

    @override
    def _run(
        self, state: RuntimeState, runtime: Runtime, run_writer: FileWriter
    ) -> CompleteRunData:
        """Run the task.

        Args:
            state: The state of the agent.
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The result of the task.
        """
        return self.agent.run(
            state=state, runtime=runtime, run_writer=run_writer
        )


class StrictlyTypedTask(StrictlyTypedBaseTask[R, Ps]):
    """A strictly typed [`Task`][conatus.tasks.default.Task] implementation."""

    agent_cls: type[BBaseAgent] = DefaultAgent

    agent: DefaultAgent

    @override
    def _run(
        self,
        state: RuntimeState,
        runtime: Runtime,
        run_writer: FileWriter,
    ) -> CompleteRunData:
        """Run the task.

        Args:
            state: The state of the agent.
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The result of the task.
        """
        return self.agent.run(
            state=state, runtime=runtime, run_writer=run_writer
        )


class MockTask(StrictlyTypedBaseTask[R, Ps]):
    """A mock [`Task`][conatus.tasks.default.Task] implementation."""

    agent_cls: type[MockAgent] = MockAgent

    agent: MockAgent

    @override
    def _run(
        self, state: RuntimeState, runtime: Runtime, run_writer: FileWriter
    ) -> CompleteRunData:
        """Run the task.

        Args:
            state: The state of the agent.
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The result of the task.
        """
        return self.agent.run(
            state=state, runtime=runtime, run_writer=run_writer
        )
