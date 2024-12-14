"""Utilities handling type hints.

We do so here partially for type-checking, since so many values are
`Any` or `Unknown`.
"""

import logging
from collections.abc import Callable, Mapping, Sequence, ValuesView
from collections.abc import Callable as ABCCallable
from dataclasses import is_dataclass
from types import UnionType
from typing import (  # noqa: UP035
    Annotated,
    Any,
    Dict,  # pyright: ignore[reportDeprecated]
    List,  # pyright: ignore[reportDeprecated]
    Literal,
    NotRequired,
    Required,
    Tuple,  # pyright: ignore[reportDeprecated]
    Union,  # pyright: ignore[reportDeprecated]
    cast,
    get_args,
    get_origin,
    get_type_hints,
    is_typeddict,
)
from typing import Literal as LiteralExt

from pydantic import TypeAdapter
from pydantic.errors import PydanticInvalidForJsonSchema
from pydantic.main import BaseModel

from conatus.actions.utils.custom_types import AnnotatedPythonTypes, ParamType

logger = logging.getLogger("conatus")


def is_json_serializable_type(type_hint: ParamType) -> bool:  # noqa: PLR0912, PLR0911, C901
    """Check if a type hint is JSON-serializable.

    This is not a perfect check, but it should cover most common cases.

    # Gotchas

    We try to check for various type aliases and dataclasses. However, if you
    define a type as an alias with the `type` keyword, the underlying value
    is inaccessible to us. This is a limitation of Python's type system.

    ```python
    ComplexType = int | str # OK
    type ComplexType = int | str # We can't access
    ```

    Args:
        type_hint: The type hint to check.

    Returns:
        Whether the type hint is JSON-serializable.

    Raises:
        ValueError: If the type hint is a `dict` or `Mapping` without at least
            two args. (Shouldn't happen.)
    """
    # Base JSON-compatible scalar types
    json_scalars = {int, float, str, bool, type(None)}

    if type_hint in json_scalars or type_hint is None:
        return True

    origin = cast("ParamType", get_origin(type_hint))
    args = cast("tuple[ParamType]", get_args(type_hint))

    # Dataclasses and Pydantic: we check whether Pydantic serializes them
    # The proof is in the pudding!
    try:
        if is_dataclass(type_hint) or BaseModel in cast(
            "list[type]", getattr(type_hint, "__mro__", [])
        ):
            logger.warning(type_hint)
            if is_dataclass(type_hint):
                try:
                    _ = TypeAdapter(type_hint).json_schema()
                except PydanticInvalidForJsonSchema:
                    return False
                return True
            try:
                _ = type_hint.model_json_schema()  # type: ignore[attr-defined]  # pyright: ignore[reportAttributeAccessIssue, reportUnknownVariableType, reportUnknownMemberType]
            except PydanticInvalidForJsonSchema:
                return False
            return True
    # This is a catch-all for cases where we can't access __mro__ or json_schema
    # but it shouldn't happen in practice.
    except (TypeError, AttributeError):  # pragma: no cover
        pass

    if is_typeddict(type_hint):
        return all(
            is_json_serializable_type(a)
            for a in cast(
                "ValuesView[ParamType]", get_type_hints(type_hint).values()
            )
        )

    # If no origin, could be a plain type like `int` or `Any` or a forward ref
    if origin is None:
        # If it's a ForwardRef, it's by definition not in json_scalars and
        # extremely unlikely to be JSON-serializable.
        if isinstance(type_hint, str):
            return False
        # Any is fine
        if type_hint is Any:
            return True
        # lists without generics are fine also
        if type_hint in {list, set, dict, tuple, frozenset}:
            return True
        # Maybe a `type` alias, which we need to unpack
        try:
            return is_json_serializable_type(type_hint.__value__)  # type: ignore[attr-defined] # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType, reportUnknownArgumentType]
        except AttributeError:
            pass
        return type_hint in json_scalars

    if origin in {Required, NotRequired}:
        return is_json_serializable_type(args[0])

    # Handle Union and Optional
    if origin is Union or origin is UnionType:  # pyright: ignore[reportDeprecated]
        # All subtypes must be JSON-serializable
        return all(is_json_serializable_type(a) for a in args)

    # Handle Annotated
    if origin is Annotated:
        # Just check the first argument as the primary type
        return is_json_serializable_type(args[0])

    # Handle Literal
    if origin is Literal:
        # Literals must hold values that are JSON scalars
        # If all literal values are JSON scalars, it's json-serializable
        return all(type(val) in json_scalars for val in args)

    # Handle sequences like list[...] or tuple[...]
    if origin in {list, List, tuple, Tuple, Sequence, set}:  # noqa: UP006 # pyright: ignore[reportDeprecated]
        # Lists/tuples: Check that contained types are JSON-serializable
        for a in args:
            if a is Ellipsis:
                # A tuple like tuple[int, ...] means all ints
                # so that's JSON-serializable
                continue
            if not is_json_serializable_type(a):
                return False
        return True

    # Handle mappings like dict[...] or Mapping[...]
    if origin in {dict, Dict, Mapping}:  # noqa: UP006 # pyright: ignore[reportDeprecated]
        # Mappings must have a JSON-serializable key type (typically str)
        # and a JSON-serializable value type
        # If it's a dict, we need at least two args. This below will not happen.
        if len(args) < 2:  # noqa: PLR2004 # pragma: no cover
            msg = f"Expected 2 arguments for {origin}, got {args}"
            raise ValueError(msg)
        key_type, val_type = args[0], args[1]
        if key_type not in {str, Any}:
            # If it's not str or Any (which might be str), fail
            return False
        return is_json_serializable_type(val_type)

    # If it's a Callable, that's not JSON-serializable
    if origin is Callable or origin is ABCCallable:
        return False

    # If it's a ClassVar, Final, etc. --> False
    if str(origin).endswith("ClassVar") or str(origin).endswith("Final"):
        return all(is_json_serializable_type(a) for a in args)

    # Too complex --> False
    return False


# This is a complex function, but it's fine, so we disable the Ruff checks.
def generate_typehint_for_llm(type_hint: ParamType) -> str:  # noqa: C901, PLR0911, PLR0912
    """Generate the type hint for the LLM.

    We use a few tricks and rules to make the generated type hint more 'human-
    readable', which here means more likely to be understood by the LLM.

    Args:
        type_hint: The original type hint.

    Returns:
        The type hint for the LLM.

    Raises:
        ValueError: If the type hint is such that `get_origin` yields None
            and `get_args` yields a non-empty tuple. (Shouldn't happen.)
    """
    # Unpack some Annotated values
    type_hint_str: str = ""
    origin = cast("ParamType", get_origin(type_hint))
    args = cast("tuple[ParamType]", get_args(type_hint))

    # If the type hint is Annotated, we unpack it
    if origin in AnnotatedPythonTypes:
        # new_args, devoid of the first string we find
        # we don't extract the string because it was done elsewhere.
        new_args: list[ParamType] = []
        found_first_string = False
        for arg in args:
            if isinstance(arg, str) and not found_first_string:
                found_first_string = True
            else:
                new_args.append(arg)
        if len(new_args) == 1:
            return generate_typehint_for_llm(new_args[0])
        # If we have multiple arguments in the expression
        type_hint_str = "Annotated["
        for arg in new_args:
            type_hint_str += f"{generate_typehint_for_llm(arg)}, "
        return (
            type_hint_str[:-2] + "]"
            if type_hint_str[-2:] == ", "
            else type_hint_str + "]"
        )

    # If the type hint is a Union, we unpack it
    if origin in {Union, UnionType}:  # pyright: ignore[reportDeprecated]
        return " | ".join([generate_typehint_for_llm(arg) for arg in args])

    # If the type is a Literal, we unpack it but without unpack it recursively
    if origin in {Literal, LiteralExt}:
        literal_values = [
            str(arg) if not isinstance(arg, str) else f"'{arg}'" for arg in args
        ]
        return f"Literal[{', '.join(literal_values)}]"

    # If there otherwise are arguments in the type_hint, we recursively
    # generate the LLM hint
    if len(get_args(type_hint)) > 0:
        if origin is None:  # pragma: no cover
            msg = f"Origin is None for type hint {type_hint}"
            msg += f" with args {args}"
            raise ValueError(msg)
        type_hint_str = f'{getattr(origin, "__name__", "")}['
        type_hint_str += ", ".join(
            [generate_typehint_for_llm(arg) for arg in args]
        )
        return type_hint_str + "]"

    if isinstance(type_hint, list | tuple):
        type_hint = cast("list[ParamType]|tuple[ParamType]", type_hint)
        args_ = [generate_typehint_for_llm(arg) for arg in type_hint]
        return f"[{", ".join(args_)}]"

    type_hint_str = str(type_hint)

    # If the type hint is a string, we add quotes around
    # NOTE: This is an issue with forwardRefs, which become quoted. I'm sure
    # there's a way to circumvent this, but it's probably a fair amount of
    # effort.
    if isinstance(type_hint, str):
        type_hint_str = f"'{type_hint}'"

    # Unpack types belonging to Typing
    if (
        getattr(type_hint, "__module__", None) == "typing"
        and "typing." in type_hint_str
    ):
        type_hint_str = type_hint_str.split("typing.")[1]

    # Remove the ugly <class '...'> from the string
    if type_hint_str.startswith("<class '") and type_hint_str.endswith("'>"):
        type_hint_str = str(type_hint)[8:-2]

    # If the type hint is None, we return "None"
    if type_hint_str == "NoneType":
        return "None"

    # Common other cases
    type_hint_simplifications = {
        "pandas.core.frame.DataFrame": "pandas.DataFrame",
    }
    if type_hint_str in type_hint_simplifications:
        return type_hint_simplifications[type_hint_str]

    return type_hint_str
