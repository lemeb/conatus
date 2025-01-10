"""Default [`Task`][conatus.tasks.default.Task] implementation."""

from typing import cast, override

from conatus.tasks.base import BaseTask, Ps, R, StrictlyTypedBaseTask


class Task(BaseTask[R, Ps]):
    """Default [`Task`][conatus.tasks.default.Task] implementation."""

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
