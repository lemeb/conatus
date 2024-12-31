"""Built-in `Action`s that are always available."""

from conatus.actions import Action, action
from conatus.actions.utils.type_hint_handling import ParamType
from conatus.utils.printshop import print_body


class Print(Action):
    """Print a message."""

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


@action
def terminate(variables: list[str]) -> None:
    """Terminate the program.

    Args:
        variables: The variables to terminate the program with.
    """
    _ = variables


@action
def print_to_console(message: str) -> None:
    """Print a message to the console.

    Warning: Your console is limited in terms of space, so be careful with
    the length of the message.

    Args:
        message: The message to print.
    """
    print_body(message)
