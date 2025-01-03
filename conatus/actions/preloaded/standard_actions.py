"""Built-in `Action`s that are always available."""

from collections import OrderedDict

from conatus.actions import Action
from conatus.actions.action import (
    _privileged_action,  # pyright: ignore[reportPrivateUsage]
    termination_action,
)
from conatus.actions.utils.type_hint_handling import ParamType, TypeOfType
from conatus.utils.printshop import print_body


class Print(Action):
    """Print a message."""

    _privileged = True

    @Action.function
    def limited_print(self, obj: ParamType, offset: int = 0) -> str:
        """Print a message.

        Args:
            obj: The object to print.
            offset: The offset to start printing from.

        Returns:
            str: The printed message.
        """
        _ = self
        return str(obj)[offset : offset + 500]


@_privileged_action(suppress_strict_mode_warning=True)
def terminate_(*args: ParamType, **kwargs: ParamType) -> None:
    """Terminate the program.

    Args:
        args: The variables to terminate the program with.
        kwargs: The keyword arguments to terminate the program with.
    """
    _ = args, kwargs


def terminate(expected_outputs: OrderedDict[str, TypeOfType]) -> Action:
    """Get an 'terminate' action that expects specific outputs.

    This function enables an
    [`Agent`](../../../api/agent.md#conatus.agents.agent.Agent) to
    have a function that can terminate a run. That function (a
    wrapped version of
    [`terminate_`](../../../api/action/preloaded/stdlib.md#conatus.actions.preloaded.standard_actions.terminate_))
    expects its inputs to be the outputs of the run. Think of
    this as a `return` statement.

    Args:
        expected_outputs: The expected outputs of the program.

    Returns:
        (Action): the Action
    """
    return termination_action(terminate_, expected_outputs)


@_privileged_action
def print_to_console(message: str) -> None:
    """Print a message to the console.

    Warning: Your console is limited in terms of space, so be careful with
    the length of the message.

    Args:
        message: The message to print.
    """
    print_body(message)
