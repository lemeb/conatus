"""Default [`Task`][conatus.tasks.default.Task] implementation."""
# pyright: reportIncompatibleVariableOverride=false

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from conatus.agents.base import DefaultAgent, MockAgent
from conatus.tasks.base import BaseTask, Ps, R, StrictlyTypedBaseTask

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from conatus.agents.base import BBaseAgent
    from conatus.io.file import FileWriter
    from conatus.runtime.runtime import Runtime
    from conatus.tasks.run import CompleteRunData


class Task(BaseTask[R, Ps]):
    """Default [`Task`][conatus.tasks.default.Task] implementation."""

    agent_cls: type[DefaultAgent] = DefaultAgent

    agent: DefaultAgent

    @override
    def _run(self, runtime: Runtime, run_writer: FileWriter) -> CompleteRunData:
        """Run the task.

        Args:
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The result of the task.
        """
        return self.agent.run(runtime=runtime, run_writer=run_writer)


class StrictlyTypedTask(StrictlyTypedBaseTask[R, Ps]):
    """A strictly typed [`Task`][conatus.tasks.default.Task] implementation."""

    agent_cls: type[BBaseAgent] = DefaultAgent

    agent: DefaultAgent

    @override
    def _run(
        self,
        runtime: Runtime,
        run_writer: FileWriter,
    ) -> CompleteRunData:
        """Run the task.

        Args:
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The result of the task.
        """
        return self.agent.run(runtime=runtime, run_writer=run_writer)


class MockTask(StrictlyTypedBaseTask[R, Ps]):
    """A mock [`Task`][conatus.tasks.default.Task] implementation."""

    agent_cls: type[MockAgent] = MockAgent

    agent: MockAgent

    @override
    def _run(self, runtime: Runtime, run_writer: FileWriter) -> CompleteRunData:
        """Run the task.

        Args:
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The result of the task.
        """
        return self.agent.run(runtime=runtime, run_writer=run_writer)
