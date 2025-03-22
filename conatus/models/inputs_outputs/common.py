"""Common utilities for the inputs and outputs of the AI models."""

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

if sys.version_info >= (3, 11):
    from typing import Self

else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        Self,
    )


def merge_str_none_args(
    left: str | None,
    right: str | None,
    *,
    concatenate_if_equal: bool = True,
) -> str | None:
    """Merge two string or None arguments.

    Args:
        left: The left string or None.
        right: The right string or None.
        concatenate_if_equal: Whether to concatenate the strings if they are
            equal.

    Returns:
        The merged string or None.
    """
    if left is None and right is None:
        return None
    if left is None:
        return right
    if right is None:
        return left
    if not concatenate_if_equal and left == right:
        return left
    return f"{left}{right}"


T = TypeVar("T")
"""Type variable for the Addable class.

In this case, `T` is the type of the complete data structure that can be
obtained from the incomplete data structure.
"""


class Addable(ABC):
    """Addable class."""

    @abstractmethod
    def __add__(self, other: Self | None) -> Self:
        """Add an incomplete tool call to an incomplete tool call.

        Args:
            other: The other incomplete tool call.

        Returns:
            The sum of the two incomplete tool calls.
        """

    def __radd__(self, other: Self | None) -> Self:
        """Add an incomplete tool call to an incomplete tool call.

        Args:
            other: The other incomplete tool call.

        Returns:
            The sum of the two incomplete tool calls.
        """
        return self.__add__(other)


class Incomplete(Addable, ABC, Generic[T]):
    """Incomplete class.

    In addition to the methods defined in [`Addable`
    ][conatus.models.inputs_outputs.common.Addable],
    this class defines a `complete` method, which converts the incomplete
    data structure to the complete data structure.
    """

    @abstractmethod
    def complete(self) -> T:
        """Complete the incomplete data structure.

        Returns:
            The complete data structure.
        """
