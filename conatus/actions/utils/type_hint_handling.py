"""Utilities handling type hints.

We do so here partially for type-checking, since so many values are
`Any` or `Unknown`.
"""

import datetime
import inspect
import json
import logging
import sys
from collections.abc import Callable as ABCCallable
from collections.abc import Callable as TypingCallable
from collections.abc import Mapping, Sequence, ValuesView
from dataclasses import is_dataclass
from enum import Enum
from inspect import Parameter, Signature
from itertools import chain
from types import NoneType, UnionType
from typing import (
    Annotated,
    Any,
    ClassVar,
    Dict,  # pyright: ignore[reportDeprecated]
    Final,
    ForwardRef,
    List,  # pyright: ignore[reportDeprecated]
    Literal,
    Optional,  # pyright: ignore[reportDeprecated]
    Tuple,  # pyright: ignore[reportDeprecated]
    Union,  # pyright: ignore[reportDeprecated]
    cast,
    get_args,
    get_origin,
    get_type_hints,
    is_typeddict,
    overload,
)
from typing import Annotated as AnnotatedExt
from typing import Literal as LiteralExt

from griffe import DocstringParameter
from pydantic import BaseModel, PydanticInvalidForJsonSchema, TypeAdapter
from typing_extensions import is_typeddict as is_typeddict_ext

from conatus._types import ExistingVariable, ParamType, TypeOfType
from conatus.utils.common_types import ArbitraryBaseModel

if sys.version_info >= (3, 11):
    from enum import IntEnum, StrEnum
    from typing import NotRequired, Required
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        NotRequired,
        Required,
    )

AnnotatedPythonTypes = {Annotated, AnnotatedExt}

IsLiteral = type[ParamType]
"""The type of a Literal type."""

IsAnnotated = type[ParamType]
"""The type of an Annotated type."""

OneOfCallables = {TypingCallable, ABCCallable}
"""The type of a one-of callable."""

logger = logging.getLogger("conatus")


class CallableType(ArbitraryBaseModel):
    """Type of a callable.

    Attributes:
        params: The parameters of the callable.
        return_: The return type of the callable.
    """

    params: list[TypeOfType]
    return_: TypeOfType


class AnnotatedType(BaseModel):
    """Type of an Annotated type.

    Attributes:
        metadata: The metadata of the Annotated type.
    """

    metadata: ParamType


class LiteralType(BaseModel):
    """Type of a Literal type.

    Attributes:
        values: The values of the Literal type.
    """

    values: list[ParamType]


class ClassVarType(ArbitraryBaseModel):
    """Type of a ClassVar type.

    Attributes:
        type_: The type of the ClassVar type.
    """

    type_: TypeOfType


class FinalType(ArbitraryBaseModel):
    """Type of a Final type.

    Attributes:
        type_: The type of the Final type.
    """

    type_: TypeOfType


class NotRequiredType(ArbitraryBaseModel):
    """Type of a NotRequired type.

    Attributes:
        type_: The type of the NotRequired type.
    """

    type_: TypeOfType


class ForwardRefType(ArbitraryBaseModel):
    """Type of a ForwardRef type.

    Attributes:
        type_: The type of the ForwardRef type.
    """

    type_: TypeOfType


OtherType = (
    AnnotatedType
    | LiteralType
    | ClassVarType
    | FinalType
    | NotRequiredType
    | ForwardRefType
)

TypeOfTypeRestrictive = TypeOfType | OtherType


def _detect_annotated_for_existing_variable(
    args: tuple[TypeOfType, ...],
) -> tuple[bool, tuple[TypeOfType, ...]]:
    """Detect whether an annotated type hint is for an existing variable.

    Args:
        args: The arguments of the type hint.

    Returns:
        Whether the type hint is for an existing variable.
    """
    new_args: list[TypeOfType] = []
    requires_existing_variable = False
    for arg in args:
        if arg == ExistingVariable or isinstance(arg, ExistingVariable):
            requires_existing_variable = True
            continue
        new_args.append(arg)
    return requires_existing_variable, tuple(new_args)


def get_restricted_annotation(
    type_hint: TypeOfType,
) -> TypeOfTypeRestrictive:
    """Get the restricted annotation of a type hint.

    Args:
        type_hint: The type hint to get the restricted annotation from.

    Returns:
        The restricted annotation of the type hint.
    """
    new_type_hint = type_hint
    if get_origin(type_hint) in AnnotatedPythonTypes:
        new_type_hint = AnnotatedType(metadata=type_hint.__metadata__)  # type: ignore[union-attr] # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType, reportUnknownArgumentType]
    elif get_origin(type_hint) is Literal:
        new_type_hint = LiteralType(values=type_hint.__args__)  # type: ignore[union-attr, arg-type] # pyright: ignore[reportAttributeAccessIssue, reportArgumentType, reportUnknownMemberType]
    elif get_origin(type_hint) is ClassVar:
        new_type_hint = ClassVarType(type_=type_hint.__args__[0])  # type: ignore[union-attr] # pyright: ignore[reportAttributeAccessIssue, reportUnknownArgumentType, reportUnknownMemberType]
    elif get_origin(type_hint) is Final:
        new_type_hint = FinalType(
            type_=get_restricted_annotation(type_hint.__args__[0])  # type: ignore[union-attr] # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType, reportUnknownArgumentType]
        )
    elif get_origin(type_hint) is NotRequired:
        new_type_hint = NotRequiredType(type_=type_hint.__args__[0])  # type: ignore[union-attr] # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType, reportUnknownArgumentType]
    # NOTE: ForwardRefs are cursed, so we're excluding from test coverage
    # for now.
    elif get_origin(type_hint) is ForwardRef:  # pragma: no cover
        new_type_hint = ForwardRefType(type_=type_hint.__forward_arg__)  # type: ignore[union-attr] # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType, reportUnknownArgumentType]
    return new_type_hint


def get_annotation(
    param: Parameter | DocstringParameter,
    func_for_forward_refs: ABCCallable[..., ParamType] | None = None,
) -> TypeOfType:
    """Get the annotation of a parameter.

    Args:
        param: The parameter to get the annotation from.
        func_for_forward_refs: The function to get the annotation from.
            (Optional, and only here as fallback for ForwardRefs.)

    Returns:
        The annotation of the parameter.
    """
    annotation = cast("ParamType | type", param.annotation)
    func = func_for_forward_refs
    if func is not None and isinstance(annotation, str):
        annotation = cast(
            "ParamType | type",
            get_type_hints(
                func,
                globalns=func.__globals__,
                include_extras=True,
            )[param.name],
        )
    if isinstance(param, Parameter):
        return annotation if annotation != param.empty else Any
    return annotation if annotation != inspect._empty else Any  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]


def get_return_annotation(sig: Signature) -> TypeOfType:
    """Get the return annotation of a signature.

    Args:
        sig: The signature to get the return annotation from.

    Returns:
        The return annotation of the signature.
    """
    return_annotation = cast(
        "ParamType | type", getattr(sig, "return_annotation", None)
    )
    if return_annotation is None:
        return None
    if return_annotation == sig.empty:
        return Any
    return return_annotation


def get_default_value(param: Parameter | DocstringParameter) -> ParamType:
    """Get the default value of a parameter.

    Args:
        param: The parameter to get the default value from.

    Returns:
        The default value of the parameter.
    """
    default = cast("ParamType | type", param.default)
    if isinstance(param, Parameter):
        return default if default != param.empty else ...
    return default if default != inspect._empty else ...  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]


def get_description_from_typehint(
    type_hint: TypeOfType,
) -> str | None:
    """Get the description from a type hint.

    Args:
        type_hint: The type hint to get the description from.

    Returns:
        The description of the type hint.
    """
    if get_origin(type_hint) in AnnotatedPythonTypes and (
        metadata := getattr(type_hint, "__metadata__", None)
    ):
        for m in cast("list[ParamType]", metadata):
            if isinstance(m, str):
                return m
    return None


# Base JSON-compatible scalar types
json_scalars = {
    int,
    float,
    str,
    bool,
    type(None),
    datetime.datetime,
    datetime.date,
}


def _is_json_serializable_type_handle_dataclass(
    type_hint: ParamType,
) -> tuple[bool, ParamType] | None:
    # NOTE: Will never happen in practice, but we keep it to tell type-checkers
    # that type_hint is never None.
    if type_hint is None:  # pragma: no cover
        return True, None
    # Dataclasses and Pydantic: we check whether Pydantic serializes them
    # The proof is in the pudding!
    try:
        if is_dataclass(type_hint) or BaseModel in cast(
            "list[type]", getattr(type_hint, "__mro__", [])
        ):
            if is_dataclass(type_hint):
                try:
                    _ = TypeAdapter(type_hint).json_schema()
                except PydanticInvalidForJsonSchema:
                    return False, ...
                return True, type_hint
            try:
                _ = type_hint.model_json_schema()  # type: ignore[attr-defined]  # pyright: ignore[reportAttributeAccessIssue, reportUnknownVariableType, reportUnknownMemberType]
            except PydanticInvalidForJsonSchema:
                return False, ...
            return True, type_hint
    # This is a catch-all for cases where we can't access __mro__ or json_schema
    # but it shouldn't happen in practice.
    except (TypeError, AttributeError):  # pragma: no cover
        pass
    return None


def _is_json_serializable_type_handle_typeddict(
    type_hint: ParamType,
) -> tuple[bool, ParamType]:
    res = (
        is_json_serializable_type(a)
        for a in cast(
            "ValuesView[ParamType]", get_type_hints(type_hint).values()
        )
    )
    for bool_value, _ in res:
        if not bool_value:
            return False, ...
    return True, type_hint


def _is_json_serializable_type_handle_enum(
    type_hint: TypeOfType,
) -> tuple[bool, TypeOfType] | tuple[None, None]:
    # TODO(lemeb): I think `Enums` that happen to be composed of only
    # JSON-serializable values can be missed. Should be doing duck typing
    # value by value.
    # CTUS-55
    # Check for string and int Enums
    # This is only available in Python 3.11+
    if inspect.isclass(type_hint):  # pragma: no cover
        is_enum = issubclass(type_hint, Enum)
        type_hint = cast("type[Enum]", type_hint)
        is_str = issubclass(type_hint, str)
        is_int = issubclass(type_hint, int)
        if is_enum and (is_str or is_int):
            return True, type_hint
        if sys.version_info >= (3, 11) and (
            issubclass(type_hint, StrEnum) or issubclass(type_hint, IntEnum)
        ):
            return True, type_hint
    return None, None


def _is_json_serializable_type_handle_none_origin(  # noqa: PLR0911
    type_hint: TypeOfType,
) -> tuple[bool, TypeOfType]:
    # NOTE: Will never happen in practice, but we keep it to tell type-checkers
    # that type_hint is never None.
    if type_hint is None:  # pragma: no cover
        return True, None
    # If it's a ForwardRef, it's by definition not in json_scalars and
    # extremely unlikely to be JSON-serializable.
    if isinstance(type_hint, str):
        return False, ...
    # Handle Enums
    res0, res1 = _is_json_serializable_type_handle_enum(type_hint)
    if res0 is not None:
        return res0, res1
    # Any is fine
    if type_hint is Any:
        return True, type_hint
    # lists without generics are fine also
    if type_hint in {list, set, dict, tuple, frozenset}:
        return True, type_hint
    # Maybe a `type` alias, which we need to unpack
    try:
        bool_value, th = is_json_serializable_type(
            type_hint=type_hint.__value__  # type: ignore[union-attr]  # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType, reportUnknownArgumentType]
        )
    except AttributeError:
        pass
    # TODO(lemeb): Make tests specifically for the `type` construct in
    # a test file that runs only with the right Python version
    # CTUS-57
    else:  # pragma: no cover
        return bool_value, th if bool_value else ...
    bool_value = type_hint in json_scalars
    return bool_value, type_hint if bool_value else ...


def _is_json_serializable_type_handle_sequence(
    args: tuple[TypeOfType, ...],
    type_hint: TypeOfType,
) -> tuple[bool, TypeOfType]:
    # NOTE: Unlike other functions, we don't 'clean' the type hint. The reason
    # for this is that reconstituting a set or tuple or list of types would
    # lead to perplexing results (e.g. list[str] -> [<class 'str'>]). For now,
    # we're just going to return the type hint as is.

    # Lists/tuples: Check that contained types are JSON-serializable
    # All the types must be JSON-serializable
    for a in args:
        if a is Ellipsis:
            # A tuple like tuple[int, ...] means all ints
            # so that's JSON-serializable
            continue
        bool_val, _ = is_json_serializable_type(a)
        if not bool_val:
            return False, ...
    return True, type_hint


def _is_json_serializable_type_handle_union(
    args: tuple[TypeOfType, ...],
) -> tuple[bool, TypeOfType]:
    # All subtypes must be JSON-serializable
    res = [is_json_serializable_type(a) for a in args]
    allowed_ths = [th for bool_value, th in res if bool_value]
    if len(allowed_ths) == 0:
        return False, ...
    if len(allowed_ths) == 1:
        return True, (
            allowed_ths[0] if allowed_ths[0] is not NoneType else None
        )
    # TODO(lemeb): Use `Union[*allowed_ths]` once we drop Python 3.10 support.
    # CTUS-54
    return True, Union[tuple(allowed_ths)]  # noqa: UP007 # pyright: ignore[reportDeprecated]


def _is_json_serializable_type_handle_literal(
    args: tuple[TypeOfType, ...],
) -> tuple[bool, TypeOfType]:
    # Literals must hold values that are JSON scalars
    # If all literal values are JSON scalars, it's json-serializable
    res = list(filter(lambda val: type(val) in json_scalars, args))
    # TODO(lemeb): Use `Literal[*tuple(res)]` once we drop Python 3.10 support.
    # CTUS-54
    return len(res) > 0, Literal[tuple(res)]


def _is_json_serializable_type_handle_mapping(
    args: tuple[TypeOfType, ...],
    type_hint: TypeOfType,
) -> tuple[bool, TypeOfType]:
    # Both the key and value types must be JSON-serializable
    res = [is_json_serializable_type(a) for a in args]
    for bool_value, _ in res:
        if not bool_value:
            return False, ...
    return True, type_hint


def is_json_serializable_value(value: ParamType) -> bool:
    """Check whether a value is JSON-serializable.

    Args:
        value: The value to check.

    Returns:
        Whether the value is JSON-serializable.
    """
    try:
        _ = json.dumps(value)
    except TypeError:
        return False
    return True


def is_json_serializable_type(type_hint: TypeOfType) -> tuple[bool, TypeOfType]:  # noqa: PLR0911, PLR0912, C901
    """Check whether part of all of a type hint is JSON-serializable.

    This function returns two values: a boolean indicating whether the type
    hint is JSON-serializable, and the part of the type hint that is
    JSON-serializable. If the type hint is never JSON-serializable, we return
    Ellipsis as the second value. If the type hint is always JSON-serializable,
    we return the type hint itself.

    More information on why we need to check for JSON-serializable-ness,
    and why we need to determine a JSON-serializable subtype of a type hint
    can be found in the [`Action` internals](
    ../internals/action.md#what-is-a-json-serializable-type) documentation.

    # Gotchas

    We try to check for various type aliases and dataclasses. However, if you
    define a type as an alias with the `type` keyword, the underlying value
    is inaccessible to us. This is a limitation of Python's type system.

    ```python
    ComplexType = int | str # OK
    # type ComplexType = int | str # We can't access
    # Also, this is only accessible in Python 3.12+
    ```

    Args:
        type_hint: The type hint to check.

    Returns:
        (bool): Whether the type is SOMETIMES JSON-serializable.
        (TypeOfType): The part of the type hint that is JSON-serializable. If
            the type hint is JSON-serializable, we return Ellipsis.
    """
    if type_hint in json_scalars or type_hint is None:
        return True, type_hint

    origin = cast("TypeOfType", get_origin(type_hint))
    args = cast("tuple[TypeOfType, ...]", get_args(type_hint))

    # If it's a Callable, that's not JSON-serializable
    if origin in OneOfCallables:
        return False, ...

    # Handle dataclasses, Pydantic, and TypedDict
    res: tuple[bool, TypeOfType] | None = (
        _is_json_serializable_type_handle_dataclass(type_hint)
    )
    if res:
        return res
    if is_typeddict(type_hint) or is_typeddict_ext(type_hint):
        return _is_json_serializable_type_handle_typeddict(type_hint)

    # If no origin, could be a plain type like `int` or `Any` or a forward ref
    if origin is None:
        return _is_json_serializable_type_handle_none_origin(type_hint)
    # Handle Union and Optional
    if origin is Union or origin is UnionType:  # pyright: ignore[reportDeprecated]
        return _is_json_serializable_type_handle_union(args)

    # Handle sequences and mappings
    if origin in {list, List, tuple, Tuple, Sequence, set}:  # noqa: UP006 # pyright: ignore[reportDeprecated]
        return _is_json_serializable_type_handle_sequence(args, type_hint)
    if origin in {dict, Dict, Mapping}:  # noqa: UP006 # pyright: ignore[reportDeprecated]
        return _is_json_serializable_type_handle_mapping(args, type_hint)

    # Handle wrapper types like Required, NotRequired, Annotated, Literal, etc.
    if origin in {Required, NotRequired, Annotated} or (
        str(origin).endswith("ClassVar") or str(origin).endswith("Final")
    ):
        existing, args = _detect_annotated_for_existing_variable(args)
        # This is a signal that the type hint is not JSON-serializable
        # because it's used to indicate that the variable is an existing
        # variable.
        if existing:
            return False, ...
        return is_json_serializable_type(args[0])
    if origin is Literal:
        return _is_json_serializable_type_handle_literal(args)

    # Handle Optional: we need to add None to the type hint
    # I have never see that happen though, so I think it's mostly for backward
    # compatibility
    if origin is Optional:  # pyright: ignore[reportDeprecated] # pragma: no cover
        return True, cast("type", is_json_serializable_type(args[0])[1]) | None

    # NOTE: NoneType is JSON-serializable, although it's not a type hint
    # Keeping this just in case this comes up
    if type_hint == NoneType:  # pragma: no cover
        return True, None

    # Too complex --> False
    return False, ...


@overload
def process_typehint(
    type_hint: TypeOfType,
    return_type: Literal["str"],
    *,
    allow_qualified_names: bool = True,
) -> str: ...


@overload
def process_typehint(
    type_hint: TypeOfType,
    return_type: Literal["set"],
    *,
    allow_qualified_names: bool = False,
) -> set[type | str]: ...


# This is a complex function, but it's fine, so we disable the Ruff checks.
def process_typehint(
    type_hint: TypeOfType,
    return_type: Literal["set", "str"] = "str",
    *,
    allow_qualified_names: bool = True,
) -> str | set[type | str]:
    """Process type hints.

    This function recursively unpacks type hints. It has two uses:

    1. To generate a type hint for the LLM. In this case, we want to return a
       string that is more likely to be understood by the LLM.
    2. To get a set of all the types/literals encountered in the type hint.
       In this case, we want to return a set of the types/literals. We use
       this to be able to know all the imports that need to be added to the
       code.

    # Examples

    ## Generating a type hint for the LLM

    ```python
    from typing import Union
    from conatus.actions.utils.type_hint_handling import process_typehint
    assert process_typehint(Union[int, str]) == "int | str"
    ```

    ## Get all the types/literals encountered in the type hint

    ```python
    from conatus.actions.utils.type_hint_handling import process_typehint
    assert process_typehint(int | str, return_type="set") == {int, str}
    ```

    Args:
        type_hint: The original type hint.
        return_type: The expected return type. If "set", return a set of the
            types/literals encountered in the type hint; if "str", return a
            human-readable string.
        allow_qualified_names: In string mode, whether to allow qualified names,
            e.g. `pandas.core.frame.DataFrame`. If this is False, we make sure
            that only the type name is returned, e.g. `DataFrame`. If you
            use this method to display a type to a LLM, you should set this
            to `True`. If you use this method to retrieve imports, you should
            set this to `False`.

    Returns:
        Either the type hint as a string or a set of the types.
    """
    # Unpack some Annotated values
    origin = cast("TypeOfType", get_origin(type_hint))
    args = cast("tuple[TypeOfType, ...]", get_args(type_hint))

    # If the type hint is Annotated, we unpack it
    if origin in AnnotatedPythonTypes:
        return _handle_annotated(
            origin=cast("type", origin),
            args=args,
            return_type=return_type,
        )

    if origin in {Union, UnionType}:  # pyright: ignore[reportDeprecated]
        return _handle_union(
            args=args,
            return_type=return_type,
        )

    if origin in {Literal, LiteralExt}:
        return _handle_literal(
            origin=origin,  # type: ignore[arg-type]
            args=args,
            return_type=return_type,
        )

    if len(get_args(type_hint)) > 0:
        return _handle_generic(
            type_hint=type_hint,
            origin=origin,
            args=args,
            return_type=return_type,
        )

    if isinstance(type_hint, list | tuple):
        type_hint = cast("list[TypeOfType] | tuple[TypeOfType, ...]", type_hint)
        return _handle_list_tuple(
            type_hint=type_hint,
            return_type=return_type,
        )

    return _handle_str_and_cleanup(
        type_hint=cast("type | str", type_hint),
        return_type=return_type,
        allow_qualified_names=allow_qualified_names,
    )


def _handle_annotated(
    *,
    origin: type,
    args: tuple[TypeOfType, ...],
    return_type: Literal["set", "str"],
) -> str | set[type | str]:
    # We check for whether the Annotated type is used to indicate that the
    # variable is an existing variable. If so, we add
    # "(only existing variables)" to the type hint.
    requires_existing, args = _detect_annotated_for_existing_variable(args)
    # new_args, devoid of the first string we find
    # we don't extract the string because it was done elsewhere.
    new_args: list[TypeOfType] = []
    found_first_string = False

    for arg in args:
        if isinstance(arg, str) and not found_first_string:
            found_first_string = True
        else:
            new_args.append(arg)

    results = [
        process_typehint(arg, return_type=return_type) for arg in new_args
    ]
    if return_type == "set":
        # Set of origin and the chain of results
        return set(chain(*results, {origin}))

    # We remove `Annotated` if there's only one argument
    if len(results) == 1:
        if requires_existing and return_type == "str":
            return str(results[0]) + " (only existing variables)"
        return results[0]

    type_hint_str = "Annotated["
    for arg in results:
        type_hint_str += f"{arg}, "
    type_hint_str = (
        type_hint_str[:-2] + "]"
        if type_hint_str[-2:] == ", "
        else type_hint_str + "]"
    )
    if requires_existing:
        type_hint_str += " (only existing variables)"
    return type_hint_str


def _handle_union(
    *,
    args: tuple[TypeOfType, ...],
    return_type: Literal["set", "str"],
) -> str | set[type | str]:
    # If the type hint is a Union, we unpack it
    if return_type == "set":
        result: set[type | str] = set()
        for arg in args:
            result = result.union(process_typehint(arg, return_type="set"))
        return result
    return " | ".join(
        [process_typehint(arg, return_type="str") for arg in args]
    )


def _handle_literal(
    *,
    origin: type,
    args: tuple[TypeOfType, ...],
    return_type: Literal["set", "str"],
) -> str | set[type | str]:
    # If the type is a Literal, we unpack it but without unpack it recursively
    if return_type == "set":
        result: set[type | str] = {origin}
        for arg in args:
            result = result.union(process_typehint(arg, return_type="set"))
        return result
    literal_values = [
        str(arg) if not isinstance(arg, str) else f"'{arg}'" for arg in args
    ]
    return f"Literal[{', '.join(literal_values)}]"


def _handle_generic(
    *,
    type_hint: TypeOfType,
    origin: TypeOfType,
    args: tuple[TypeOfType, ...],
    return_type: Literal["set", "str"],
) -> str | set[type | str]:
    # If there otherwise are arguments in the type_hint, we recursively
    # generate the LLM hint
    if origin is None:  # pragma: no cover
        msg = f"Origin is None for type hint {type_hint} with args {args}"
        raise ValueError(msg)
    if return_type == "set":
        result: set[type | str] = {cast("type", origin)}
        for arg in args:
            result = result.union(process_typehint(arg, return_type="set"))
        return result
    type_hint_str = f"{getattr(origin, '__name__', '')}["
    type_hint_str += ", ".join(
        [process_typehint(arg, return_type="str") for arg in args]
    )
    return type_hint_str + "]"


def _handle_list_tuple(
    *,
    type_hint: list[TypeOfType] | tuple[TypeOfType, ...],
    return_type: Literal["set", "str"],
) -> str | set[type | str]:
    # If type_hint is a list or tuple, generate LLM hints for each element
    if return_type == "set":
        result: set[type | str] = set()
        for arg in type_hint:
            result = result.union(process_typehint(arg, return_type="set"))
        return result
    args_ = [process_typehint(arg, return_type="str") for arg in type_hint]
    return f"[{', '.join(args_)}]"


def _handle_str_and_cleanup(
    *,
    type_hint: type | str,
    return_type: Literal["set", "str"],
    allow_qualified_names: bool = True,
) -> str | set[type | str]:
    # If the type hint is a string, we add quotes around
    # NOTE: This is an issue with forwardRefs, which become quoted. I'm sure
    # there's a way to circumvent this, but it's probably a fair amount of
    # effort.
    if isinstance(type_hint, str):
        # In set-mode, if the type hint is a string, return it as is.
        if return_type == "set":
            return {type_hint}
        return f"'{type_hint}'"

    # Now we're sure that type_hint is a type
    if return_type == "set":
        return {type_hint}
    # We convert to string to do the final processing
    type_hint_str = (
        str(type_hint) if allow_qualified_names else type_hint.__name__
    )
    # If type_hint is a type, return the type object rather than its string.
    # Unpack types belonging to Typing
    if (
        getattr(type_hint, "__module__", None) == "typing"
        and "typing." in type_hint_str
    ):
        type_hint_str = type_hint_str.split("typing.")[1]
    # Remove the ugly <class '...'> from the string
    if type_hint_str.startswith("<class '") and type_hint_str.endswith("'>"):
        type_hint_str = type_hint_str[8:-2]
    # If the type hint is None, we return "None"
    if type_hint_str == "NoneType":
        return "None"
    # Common other cases
    type_hint_simplifications = {
        "pandas.core.frame.DataFrame": "pandas.DataFrame",
        "pandas.core.series.Series": "pandas.Series",
    }
    if type_hint_str in type_hint_simplifications:
        return type_hint_simplifications[type_hint_str]
    return type_hint_str
