"""Default [`Task`][conatus.tasks.default.Task] implementation."""
# pyright: reportIncompatibleVariableOverride=false

import sys
from typing import cast

from conatus.agents.base import DefaultAgent
from conatus.tasks.base import BaseTask, Ps, R, StrictlyTypedBaseTask

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


class Task(BaseTask[R, Ps]):
    """Default [`Task`][conatus.tasks.default.Task] implementation."""

    agent_cls: type[DefaultAgent] = DefaultAgent

    agent: DefaultAgent

    @override
    def run(self, *args: Ps.args, **kwargs: Ps.kwargs) -> R:
        """Run the task.

        Args:
            *args: The arguments to pass to the task.
            **kwargs: The keyword arguments to pass to the task.

        Returns:
            The result of the task.
        """
        return cast("R", 1)


class StrictlyTypedTask(StrictlyTypedBaseTask[R, Ps]):
    """A strictly typed [`Task`][conatus.tasks.default.Task] implementation."""

    @override
    def run(self, *args: Ps.args, **kwargs: Ps.kwargs) -> R:
        """Run the task.

        Returns:
            The result of the task.
        """
        return cast("R", 1)
