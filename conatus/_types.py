"""Types used throughout the library."""

# pyright: reportImportCycles=false

from __future__ import annotations

import sys
from collections.abc import AsyncIterator, Callable, Coroutine, Mapping
from types import FunctionType as PyFunctionType
from types import GenericAlias, MethodType, UnionType
from typing import TYPE_CHECKING, Annotated, Literal, TypeAlias, TypeVar

if TYPE_CHECKING:
    from conatus.actions.action import Action, ActionBlueprint
    from conatus.actions.starter_packs import ActionStarterPack

if sys.version_info >= (3, 12):
    from typing import TypeAliasType, TypedDict, override
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypeAliasType,
        TypedDict,
        override,
    )

if sys.version_info >= (3, 11):
    from typing import Required
else:  # pragma: no cover
    from typing_extensions import Required  # pyright: ignore[reportUnreachable]


TypeOfType = (
    object | GenericAlias | TypeAliasType | UnionType | TypeVar | str | type
)
"""The type of a type hint.

Unfortunately, we have to include [`object`][object] here, since
some of the type hints we deal with (e.g. [`Annotated`][typing.Annotated])
are a typing special form, meaning that their type
[cannot be expressed in a Python file](
https://stackoverflow.com/questions/78845949), at least as of Python 3.13.
"""


ParamType = object | None
"""The type of a parameter.

This is essentially a more rigorous version of [`Any`][typing.Any].
"""

FunctionType = PyFunctionType | MethodType | Callable[..., ParamType]
"""The type of a function.

Can be either a [Python function][types.FunctionType] or a
[method][types.MethodType].
"""


class NotGiven:
    """A sentinel object to represent a missing argument."""

    def __bool__(self) -> Literal[False]:
        """Return False."""
        return False

    @override
    def __repr__(self) -> str:
        """Return the string representation of the sentinel object."""
        return "NOT_GIVEN"


V = TypeVar("V")

# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53

OptionalArg: TypeAlias = V | NotGiven
"""Optional argument type.

This is a type that can be either a value or the [`NotGiven`
][conatus._types.NotGiven] sentinel object.
"""

CTUS_NOT_GIVEN = NotGiven()
"""Not given sentinel object, specific to our project."""

PrimitiveType = str | int | float | bool | None
"""Primitive type."""

SimpleDict = Mapping[str, PrimitiveType | Mapping[str, PrimitiveType] | None]
"""Simple dictionary type with max depth of 2."""


# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53

ExpectedTaskInputType: TypeAlias = Literal["none", "singleton", "list", "dict"]
"""The type of the expected task input.

Possible values are:

- `"none"`: The task has no input.
- `"singleton"`: The task has a single input.
- `"list"`: The task has a list of inputs.
- `"dict"`: The task has a dictionary of inputs.
"""

ExpectedTaskOutputType: TypeAlias = ExpectedTaskInputType
"""The type of the expected task output."""


class FunctionDefinition(TypedDict, total=False):
    """A function definition mirroring OpenAI's FunctionDefinition."""

    name: Required[str]
    """The name of the function."""
    description: Required[str]
    """The description of the function."""
    parameters: Required[dict[str, ParamType]]
    """The parameters of the function."""
    strict: Required[bool]
    """Whether the function is strict."""


class StructuredOutputDefinition(TypedDict, total=False):
    """A structured output definition."""

    name: Required[str]
    """The name of the structured output."""
    description: Required[str]
    """The description of the structured output."""
    schema: Required[dict[str, ParamType]]
    """The schema of the structured output."""
    strict: Required[bool]
    """Whether the structured output is strict."""


class ExistingVariable:
    """An annotation marker to indicate that a variable already exists."""


T = TypeVar("T")
Existing = Annotated[T, ExistingVariable]

"""An annotated type to indicate that a variable already exists.

In practice, Existing is a marker class that is used for an [`Action`
][conatus.actions.action.Action] or [`ActionBlueprint`
][conatus.actions.action.ActionBlueprint] to indicate that only existing
variables should be used. This means, in practice, that an AI will not be
able to pass a value for the variable, even if the type is JSON-compatible.
"""

RawAction: TypeAlias = (
    "Action | ActionBlueprint | ActionStarterPack | FunctionType"
)
"""A raw action that can be converted to an action.

Can be either:

- An instance of [`Action`][conatus.actions.action.Action]
- An instance of [`ActionBlueprint`][conatus.actions.action.ActionBlueprint]
- An instance of [`ActionStarterPack`
  ][conatus.actions.starter_packs.ActionStarterPack]
- A function, as defined by the [`FunctionType`][conatus._types.FunctionType]
  type.
"""

IteratorAsyncFn = Callable[
    ..., Coroutine[ParamType, ParamType, AsyncIterator[T]]
]
"""A async function that yields an async iterator."""

AsyncFn = Callable[..., Coroutine[ParamType, ParamType, T]]
"""A async function that returns a value."""
