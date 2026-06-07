"""Built-in `Action`s that are always available."""

from collections import OrderedDict

from conatus.actions.action import Action, TypedAction
from conatus.actions.decorators import (
    _privileged_action,  # pyright: ignore[reportPrivateUsage]
    termination_action,
)
from conatus_common._types import ParamType, TypeOfType
from conatus_common.printshop import print_body


class Print(Action):
    """Print a message."""

    _privileged: bool = True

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


class Terminate(TypedAction[[tuple[ParamType]], None]):
    """Terminate the program."""

    _privileged: bool = True
    strict_mode: bool = False

    @Action.function
    def terminate(self, *args: ParamType, **kwargs: ParamType) -> None:
        """Terminate the program.

        Args:
            args: The variables to terminate the program with.
            kwargs: The keyword arguments to terminate the program with.
        """
        _ = args
        if self.runtime_state is not None:
            for k, v in kwargs.items():
                _ = self.runtime_state.add_result(v, variable_name=k)
            self.runtime_state.termination_sentinel = True


def terminate(
    expected_outputs: OrderedDict[str, tuple[TypeOfType, str]],
) -> Action:
    """Get an 'terminate' action that expects specific outputs.

    This function enables an [`Agent`][conatus.agents.Agent] to
    have a function that can terminate a run. That function (a
    wrapped version of [`terminate_`
    ][conatus.actions.preloaded.standard_actions.terminate_]) expects its
    inputs to be the outputs of the run. Think of this as a `return`
    statement.

    Args:
        expected_outputs: The expected outputs of the program. The keys are
            the names of the outputs, and the values are a tuple containing
            the type of the output and its description.

    Returns:
        (Action): the Action
    """
    terminate_action_instance = Terminate(direct_execute=False)
    return termination_action(terminate_action_instance, expected_outputs)


@_privileged_action
def print_to_console(message: str) -> None:
    """Print a message to the console.

    Warning: Your console is limited in terms of space, so be careful with
    the length of the message.

    Args:
        message: The message to print.
    """
    print_body(message)
