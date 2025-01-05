"""Common processing functions across all modules."""

from typing import Literal

from conatus.utils.reserved_names import (
    CONATUS_RESERVED_NAMES,
    PYTHON_BUILTIN_NAMES,
)


def check_name_is_not_reserved(
    name: str, kind: Literal["action", "variable"]
) -> None:
    """Check if the name of an action or variable is not reserved.

    # For [`Action`][conatus.actions.Action] classes and subclasses

    In general, this function will be called when the `name` attribute is
    set on the class. But if you want to do modifications before the
    class is created, you can call this function directly.

    # For inputs and outputs of [`Agent`][conatus.agents.Agent]

    This function will be called when the inputs and outputs are
    normalized.

    Args:
        name: The name to check.
        kind: The kind of the name. Either "action" or "variable".

    Raises:
        ValueError: If the name is reserved.
    """
    if name in PYTHON_BUILTIN_NAMES:
        msg = (
            f"The name of this {kind} ('{name}') overrides a Python "
            "built-in name. Please choose a different name."
        )
        raise ValueError(msg)

    if name in CONATUS_RESERVED_NAMES:
        msg = (
            f"The name of this {kind} ('{name}') overrides a Conatus "
            "reserved name. Please choose a different name."
        )
        raise ValueError(msg)
