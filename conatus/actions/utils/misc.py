"""Various utility functions."""

from inspect import FrameInfo


def detect_deepcopy(stack: list[FrameInfo]) -> bool:
    """Detect if the current function is a copy or deepcopy call.

    A little crude, but it checks that one of the functions in the stack
    is either copy or deepcopy and that there is a _reconstruct function
    in the stack. This makes sure that folks that call a custom function
    called copy are safe.

    Args:
        stack: The stack of the current function.

    Returns:
        bool: True if the current function is a copy or deepcopy call.
    """
    return (
        any("copy" in frame.function for frame in stack)
        or any("deepcopy" in frame.function for frame in stack)
    ) and any("_reconstruct" in frame.function for frame in stack)
