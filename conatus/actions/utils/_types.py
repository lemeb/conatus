"""Types used in the actions module."""

import enum
import inspect
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from inspect import Parameter, Signature
from types import GenericAlias, UnionType
from typing import (
    Annotated,
    Any,
    ClassVar,
    Final,
    ForwardRef,
    Literal,
    NotRequired,
    TypeAliasType,
    TypeVar,
    cast,
    get_origin,
    override,
)
from typing import Annotated as AnnotatedExt

from _griffe.docstrings.models import DocstringParameter
from pydantic._internal._model_construction import ModelMetaclass
from pydantic.config import ConfigDict
from pydantic.main import BaseModel

from conatus.utils.printshop import blue, green, grey

AnnotatedPythonTypes = {Annotated, AnnotatedExt}
IsLiteral = type[Any]  # pyright: ignore[reportExplicitAny]
IsAnnotated = type[Any]  # pyright: ignore[reportExplicitAny]

ParamType = Any  # pyright: ignore[reportExplicitAny]
FunctionType = Callable[..., Any]  # pyright: ignore[reportExplicitAny]

PRINT_TYPE_OF_TYPE = True

# NOTE: We have this weird construct because, when we build the type-hinting
# models, we want to think about types of types. Of course, we want to validate
# values that can be inputs or outputs of the functions. These values have
# types.
#
# But we also need to store the **type** of the values. We need it because
# we operate some operations on the types, such as:
#   - extracting metadata from Annotated types
#   - knowing how to represent the type to the LLM
#   - filtering the runtime variable to know which ones to expose to the LLM
#   - etc.
#
# And so we need to know the type of the type. And that's when you start
# going into Python internals. For instance, Literal['mean', 'median'] is not
# of type type, but of type typing._LiteralGenericAlias, which is an internal
# CPython type. We can't store it that way, because Pydantic and Mypy freak
# out and this is highly subject to change in further Python versions.
# Pydantic is also subject to these constraints, by the way:
# https://github.com/pydantic/pydantic/blob/6f31f8f68ef011f84357330186f603ff295312fd/pydantic/_internal/_typing_extra.py#L32
#
# We pass these types of types to Pydantic in two cases: during the
# `create_model` call and when we create the `ParamInfoFromSignature`
# instance. The problem is that Pydantic handles it differently in each case:
#   - during `create_model`, Pydantic accepts pretty much anything, and handles
#     something like `Literal['mean', 'median']` gracefully, presumably thanks
#     to their internal plumbing.
#   - during the `ParamInfoFromSignature` instance creation, it doesn't
#     accept `Literal['mean', 'median']` as a type and raises an error. And,
#     because of the internal representation details mentioned above, we end up
#     with a value that has no discernable type to check against.
#
# And so we have to create this type of type label, along with some custom
# processing to handle it.
#

cfg_all_types = ConfigDict(arbitrary_types_allowed=True)

TypeOfType = (
    Any  # pyright: ignore[reportExplicitAny]
    | GenericAlias
    | TypeAliasType
    | UnionType
    | TypeVar
    | str
)


class CallableType(BaseModel):
    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    params: list[TypeOfType]
    return_: TypeOfType


class AnnotatedType(BaseModel):
    metadata: Any  # pyright: ignore[reportExplicitAny]


class LiteralType(BaseModel):
    values: list[Any]  # pyright: ignore[reportExplicitAny]


class ClassVarType(BaseModel):
    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    type_: TypeOfType


class FinalType(BaseModel):
    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    type_: TypeOfType


class NotRequiredType(BaseModel):
    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    type_: TypeOfType


class ForwardRefType(BaseModel):
    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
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


class ParamKind(enum.IntEnum):
    """Copy of the `_ParameterKind` enum from the `inspect` module.

    Since this enum is private, we don't want to take any risks.
    """

    POSITIONAL_ONLY = 0
    POSITIONAL_OR_KEYWORD = 1
    VAR_POSITIONAL = 2
    KEYWORD_ONLY = 3
    VAR_KEYWORD = 4

    @override
    def __str__(self) -> str:
        return f"{self.name} ({self.value})"


def get_restricted_annotation(
    type_hint: TypeOfType,
) -> TypeOfTypeRestrictive:
    new_type_hint = type_hint
    if get_origin(type_hint) in AnnotatedPythonTypes:
        new_type_hint = AnnotatedType(metadata=type_hint.__metadata__)  # type: ignore[union-attr] # pyright: ignore[reportAttributeAccessIssue, reportUnknownMemberType]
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


def get_annotation(param: Parameter | DocstringParameter) -> TypeOfType:
    if isinstance(param, Parameter):
        return param.annotation if param.annotation != param.empty else Any  # pyright: ignore[reportAny]
    return param.annotation if param.annotation != inspect._empty else Any  # type: ignore[comparison-overlap] # noqa: SLF001 # pyright: ignore[ reportPrivateUsage]


def get_return_annotation(sig: Signature) -> TypeOfType:
    return_annotation = getattr(sig, "return_annotation", None)
    if return_annotation is None:
        return None
    if return_annotation == sig.empty:
        return Any
    return return_annotation  # pyright: ignore[reportAny]


def get_default_value(param: Parameter | DocstringParameter) -> ParamType:  # pyright: ignore[reportExplicitAny, reportAny]
    if isinstance(param, Parameter):
        return param.default if param.default != param.empty else ...  # pyright: ignore[reportAny]
    return param.default if param.default != inspect._empty else ...  # type: ignore[comparison-overlap] # noqa: SLF001 # pyright: ignore[ reportPrivateUsage]


def get_description_from_typehint(
    type_hint: TypeOfType,
) -> str | None:
    if get_origin(type_hint) in AnnotatedPythonTypes and (
        metadata := getattr(type_hint, "__metadata__", None)
    ):
        for m in metadata:  # pyright: ignore[reportAny]
            if isinstance(m, str):
                return m
    return None


def add_indentation(text: str, indentation: int) -> str:
    """Add indentation to a text.

    If we detect a newline at the end of the text, we add a newline at the end
    of the result. That way we don't get an ugly last line with dangling
    indentation.

    Returns:
        The text with indentation added.
    """
    add_new_line = False
    if len(text) == 0:
        return text
    if text[-1] == "\n":
        text = text[:-1]
        add_new_line = True
    return "\n".join(" " * indentation + line for line in text.split("\n")) + (
        "\n" if add_new_line else ""
    )


class DocstringParsingError(Exception):
    """Error raised when parsing a docstring fails."""


class FunctionExtractionError(Exception):
    """Error raised when extracting function information fails.

    This error is meant to be raised when logical errors are found (e.g.
    there is a mismatch between what's written in the docstring and what's
    written in the signature.)
    """


class ArgForPrint(BaseModel):
    """Argument for pretty printing.

    Attributes:
        type_hint: The type hint of the argument.
        description: The description of the argument.
        name: The name of the argument.
        kind: The kind of the argument.
        default_value: The default value of the argument.
    """

    # Mandatory attributes
    description: str | None
    type_hint: str | Any  # pyright: ignore[reportExplicitAny]

    # Optional attributes
    name: str | None = None
    type_hint_for_llm: str | None = None
    kind: ParamKind | None = None
    default_value: ParamType | None = None  # pyright: ignore[reportExplicitAny]
    is_required: bool | None = None
    json_serializable: bool | None = None

    # Flags
    from_signature: bool = False

    @override
    def __str__(self) -> str:
        repr_str: str = ""
        json_ok = ""
        if self.name:
            repr_str += f"- {blue('Name')}: {self.name}\n"

        if self.json_serializable is not None:
            json_ok = " " + (
                ("(" + green("JSON OK") + ")")
                if self.json_serializable
                else ("(" + grey("Not JSON OK") + ")")
            )

        desc = self.description or grey("<No description>")
        fa = " (if in Annotated)" if self.from_signature else ""
        repr_str += f"- {blue('Description' + fa)}: {desc}\n"
        th = cast("type", self.type_hint)
        type_hint, type_type_hint = str(th), str(type(th))
        repr_str += f"- {blue('Type hint')}: {type_hint}{json_ok}\n"
        repr_str += (
            grey(f"-- Type of type hint: {type_type_hint}") + "\n"
            if PRINT_TYPE_OF_TYPE
            else ""
        )

        if self.type_hint_for_llm:
            repr_str += (
                f"- {blue('Type hint shown to the LLM')}: "
                f"'{ self.type_hint_for_llm }'\n"
            )
        if self.is_required is not None:
            repr_str += f"- {blue('Required')}: {self.is_required}\n"
        if self.kind:
            repr_str += f"- {blue('Kind of parameter')}: {self.kind}\n"
        if dv := self.default_value:
            default_value = (
                str(dv) if dv != Ellipsis else grey("<No default value>")  # pyright: ignore[reportAny]
            )
            repr_str += f"- {blue('Default value')}: {default_value}\n"
        return repr_str


class ParamInfoFromDocstring(BaseModel):
    """Information about a raw parameter (according to the docstring).

    Attributes:
        raw_type_hint: The type hint of the parameter.
        description: The description of the parameter.
        default_value: The default value of the parameter.
    """

    raw_type_hint: str | Any  # pyright: ignore[reportExplicitAny]
    description: str | None
    default_value: ParamType | None  # pyright: ignore[reportExplicitAny]

    @override
    def __str__(self) -> str:
        return str(
            ArgForPrint(
                type_hint=self.raw_type_hint,
                description=self.description,
                default_value=self.default_value,
            )
        )


class ReturnInfoFromDocstring(BaseModel):
    """Information about a raw return parameter (according to the docstring).

    Attributes:
        name: The name of the return parameter.
        raw_type_hint: The type hint of the return parameter.
        description: The description of the return parameter.
    """

    name: str | None
    raw_type_hint: str | Any  # pyright: ignore[reportExplicitAny]
    description: str | None

    @override
    def __str__(self) -> str:
        return str(
            ArgForPrint(
                name=self.name,
                type_hint=self.raw_type_hint,
                description=self.description,
            )
        )


class FunctionInfoFromDocstring(BaseModel):
    """Structured function info from docstring."""

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    description: str | None
    parameters: OrderedDict[str, ParamInfoFromDocstring]
    returns: list[ReturnInfoFromDocstring]

    @override
    def __str__(self) -> str:
        repr_str = "Function info (inferred from docstring):\n"
        if len(self.parameters) == 0:
            repr_str += grey("  - No parameter information\n")
        for param_name, param_info in self.parameters.items():
            repr_str += f"  - {green('Parameter ' + param_name)}:\n"
            repr_str += add_indentation(param_info.__str__(), 4)
        if len(self.returns) == 0:
            repr_str += grey("  - No return information\n")
        for i, return_info in enumerate(self.returns):
            repr_str += f"  - {green('Return #' + str(i))}:\n"
            repr_str += add_indentation(return_info.__str__(), 4)
        return repr_str


class ReturnInfoFromSignature(BaseModel):
    """Information about a raw return parameter (according to the signature).

    Attributes:
        raw_type_hint: The raw type hint of the return parameter (for Pydantic).
        description: The description of the return parameter.
    """

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    raw_type_hint: Any  # pyright: ignore[reportExplicitAny]
    description: str | None

    @override
    def __str__(self) -> str:
        return str(
            ArgForPrint(
                type_hint=self.raw_type_hint,  # pyright: ignore[reportAny]
                description=self.description,
                from_signature=True,
            )
        )


class ParamInfoFromSignature(BaseModel):
    """Information about a raw parameter (according to the signature).

    Attributes:
        raw_type_hint: The raw type hint of the parameter (for Pydantic).
        kind: The kind of the parameter.
        description: The description of the parameter.
        default_value: The default value of the parameter.
        is_required: Whether the parameter is required.
        json_serializable: Whether the parameter is JSON serializable.
    """

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    kind: ParamKind
    raw_type_hint: Any  # pyright: ignore[reportExplicitAny]
    description: str | None
    default_value: ParamType  # pyright: ignore[reportExplicitAny]
    is_required: bool
    json_serializable: bool = False

    @override
    def __str__(self) -> str:
        return str(
            ArgForPrint(
                type_hint=self.raw_type_hint,  # pyright: ignore[reportAny]
                kind=self.kind,
                default_value=self.default_value,  # pyright: ignore[reportAny]
                is_required=self.is_required,
                description=self.description,
                from_signature=True,
                json_serializable=self.json_serializable,
            )
        )


class FunctionInfoFromSignature(BaseModel):
    """Structured function info from signature."""

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    parameters: OrderedDict[str, ParamInfoFromSignature]
    returns: ReturnInfoFromSignature

    @override
    def __str__(self) -> str:
        repr_str = "Function info (inferred from signature):\n"
        if len(self.parameters) == 0:
            repr_str += grey("  - No parameter information\n")
        for param_name, param_info in self.parameters.items():
            repr_str += f"  - {green('Parameter ' + param_name)}:\n"
            repr_str += add_indentation(param_info.__str__(), 4)
        repr_str += f"  - {green('Returns')}:\n"
        repr_str += add_indentation(self.returns.__str__(), 4)
        return repr_str


class ReturnInfo(BaseModel):
    """Information about a return parameter.

    Attributes:
        type_hint: The type hint of the return parameter.
        type_hint_for_llm: The type hint of the return parameter for the LLM.
        description: The description of the return parameter.
    """

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    type_hint: Any  # pyright: ignore[reportExplicitAny]
    type_hint_for_llm: str
    description: str | None

    @override
    def __str__(self) -> str:
        return str(
            ArgForPrint(
                type_hint=self.type_hint,  # pyright: ignore[reportAny]
                type_hint_for_llm=self.type_hint_for_llm,
                description=self.description,
            )
        )


class ParamInfo(BaseModel):
    """Information about a parameter.

    Attributes:
        type_hint: The raw type hint of the parameter.
        type_hint_for_llm: The type hint of the parameter for the LLM.
        kind: The kind of the parameter.
        description: The description of the parameter.
        default_value: The default value of the parameter.
        is_required: Whether the parameter is required.
        json_serializable: Whether the paramter can be serialized to JSON.
    """

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    type_hint: Any  # pyright: ignore[reportExplicitAny]
    type_hint_for_llm: str
    kind: ParamKind
    description: str | None
    default_value: ParamType  # pyright: ignore[reportExplicitAny]
    is_required: bool
    json_serializable: bool | None = None

    @override
    def __str__(self) -> str:
        return str(
            ArgForPrint(
                type_hint=self.type_hint,  # pyright: ignore[reportAny]
                type_hint_for_llm=self.type_hint_for_llm,
                kind=self.kind,
                description=self.description,
                default_value=self.default_value,  # pyright: ignore[reportAny]
                is_required=self.is_required,
                json_serializable=self.json_serializable,
            )
        )


class FunctionInfo(BaseModel):
    """Structured function info.

    Attributes:
        fn_name: The name of the function.
        description: The description of the function.
        parameters: The parameters of the function.
        returns: The return parameter of the function. (Can be multiple)
    """

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    fn_name: str
    description: str | None
    parameters: OrderedDict[str, ParamInfo]
    returns: ReturnInfo | list[ReturnInfo]

    @override
    def __str__(self) -> str:
        repr_str = "Function info:\n"
        repr_str += f"- {green('Name')}: '{self.fn_name}'\n"
        repr_str += f"- {green('Description')}: '{self.description}'\n"
        if len(self.parameters) == 0:
            repr_str += grey("  - No parameter information\n")
        for param_name, param_info in self.parameters.items():
            repr_str += f"  - {green('Parameter ' + param_name)}:\n"
            repr_str += add_indentation(param_info.__str__(), 4)
        if isinstance(self.returns, list):
            for i, return_info in enumerate(self.returns):
                repr_str += f"  - {green('Return ' + str(i))}:\n"
                repr_str += add_indentation(return_info.__str__(), 4)
        else:
            repr_str += f"  - {green('Returns')}:\n"
            repr_str += add_indentation(self.returns.__str__(), 4)
        return repr_str


@dataclass
class FunctionPydanticModels:
    """Pydantic models for the function info."""

    input_model: ModelMetaclass
    output_model: ModelMetaclass | None
