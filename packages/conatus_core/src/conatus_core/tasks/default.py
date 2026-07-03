"""Default [`Task`][conatus_core.tasks.default.Task] implementation."""
# pyright: reportIncompatibleVariableOverride=false

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, cast, overload

from conatus_core.agents.base import Agent, MockAgent
from conatus_core.tasks.base import (
    R2,
    BaseTask,
    Ps,
    Ps2,
    R,
    StrictlyTypedBaseTask,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from conatus_common.io.file import FileWriter

    from conatus_core.runtime.runtime import Runtime
    from conatus_core.tasks.run import CompleteRunData

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


class Task(BaseTask[R, Ps]):
    """Default [`Task`][conatus_core.tasks.default.Task] implementation."""

    agent_cls: type[Agent[R, Ps]] = Agent[R, Ps]

    agent: Agent[R, Ps]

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

    @overload
    def __call__(self, func: Callable[Ps2, R2], /) -> Task[R2, Ps2]: ...

    @overload
    def __call__(self, *args: Ps.args, **kwargs: Ps.kwargs) -> R: ...

    @override  # type: ignore[misc]
    def __call__(  # pyright: ignore[reportInconsistentOverload]
        self,
        func: Callable[Ps2, R2] | None = None,
        *args: Ps.args,
        **kwargs: Ps.kwargs,
    ) -> Task[R2, Ps2] | R:
        """Run the task.

        This is a convenience method to run the task.

        Args:
            func: The function to use as the task.
            *args: The arguments to pass to the task.
            **kwargs: The keyword arguments to pass to the task.

        Returns:
            The result of the task.
        """
        if func is not None:
            if callable(func):
                return cast(
                    "Task[R2, Ps2]", super().__call__(func, *args, **kwargs)
                )
            args = (func, *args)  # type: ignore[unreachable]  # pyright: ignore[reportUnreachable]
        return self.run(*args, **kwargs)


class StrictlyTypedTask(StrictlyTypedBaseTask[R, Ps]):
    """A strictly typed [`Task`][conatus_core.tasks.default.Task] implementation."""  # noqa: E501

    agent_cls: type[Agent[R, Ps]] = Agent[R, Ps]

    agent: Agent[R, Ps]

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


class MockTask(Task[R, Ps]):
    """A mock [`Task`][conatus_core.tasks.default.Task] implementation."""

    agent_cls: type[MockAgent[R, Ps]] = MockAgent[R, Ps]

    agent: MockAgent[R, Ps]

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
