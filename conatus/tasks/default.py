"""Default [`Task`][conatus.tasks.default.Task] implementation."""
# pyright: reportIncompatibleVariableOverride=false

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, cast, overload

from conatus.agents.base import BaseAgent, DefaultAgent, MockAgent
from conatus.tasks.base import (
    R2,
    A,
    BaseTask,
    Ps,
    Ps2,
    R,
    StrictlyTypedBaseTask,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from conatus.io.file import FileWriter
    from conatus.runtime.runtime import Runtime
    from conatus.tasks.run import CompleteRunData

# TypeVar(..., default=...) is only available in Python 3.13 and later.
if sys.version_info >= (3, 13):
    from typing import TypeVar  # pyright: ignore[reportUnreachable]
else:  # pragma: no cover
    from typing_extensions import TypeVar

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

Ag = TypeVar("Ag", bound=BaseAgent, default=DefaultAgent)


class Task(BaseTask[R, Ps, Ag]):
    """Default [`Task`][conatus.tasks.default.Task] implementation."""

    agent_cls: type[Ag] = cast("type[Ag]", DefaultAgent)

    agent: Ag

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
    def __call__(self, func: Callable[Ps2, R2], /) -> Task[R2, Ps2, Ag]: ...

    @overload
    def __call__(self, *args: Ps.args, **kwargs: Ps.kwargs) -> R: ...

    @override  # type: ignore[misc]
    def __call__(  # pyright: ignore[reportInconsistentOverload]
        self,
        func: Callable[Ps2, R2] | None = None,
        *args: Ps.args,
        **kwargs: Ps.kwargs,
    ) -> Task[R2, Ps2, Ag] | R:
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
                    "Task[R2, Ps2, Ag]", super().__call__(func, *args, **kwargs)
                )
            args = (func, *args)  # pyright: ignore[reportUnreachable]
        return self.run(*args, **kwargs)


class StrictlyTypedTask(StrictlyTypedBaseTask[R, Ps, A]):
    """A strictly typed [`Task`][conatus.tasks.default.Task] implementation."""

    agent_cls: type[A] = cast("type[A]", DefaultAgent)

    agent: A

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


class MockTask(Task[R, Ps, MockAgent]):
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
