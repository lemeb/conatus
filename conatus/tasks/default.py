"""Default [`Task`][conatus.tasks.default.Task] implementation."""
# pyright: reportIncompatibleVariableOverride=false

import sys

from conatus.agents.base import (
    DefaultAgent,
)
from conatus.runtime.runtime import AgentRuntime
from conatus.runtime.state import AgentRuntimeState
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
        self, state: AgentRuntimeState, runtime: AgentRuntime
    ) -> CompleteRunData:
        """Run the task.

        Args:
            state: The state of the agent.
            runtime: The runtime of the agent.

        Returns:
            The result of the task.
        """
        return self.agent.run(state=state, runtime=runtime)


class StrictlyTypedTask(StrictlyTypedBaseTask[R, Ps]):
    """A strictly typed [`Task`][conatus.tasks.default.Task] implementation."""

    agent_cls: type[DefaultAgent] = DefaultAgent

    agent: DefaultAgent

    @override
    def _run(
        self, state: AgentRuntimeState, runtime: AgentRuntime
    ) -> CompleteRunData:
        """Run the task.

        Args:
            state: The state of the agent.
            runtime: The runtime of the agent.

        Returns:
            The result of the task.
        """
        return self.agent.run(state=state, runtime=runtime)
