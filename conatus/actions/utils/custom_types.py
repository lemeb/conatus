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
from pydantic.fields import Field
from pydantic.main import BaseModel
from pydantic.types import Discriminator, Tag

from conatus.utils.printshop import blue, green, grey

AnnotatedPythonTypes = {Annotated, AnnotatedExt}

ParamType = object | None
FunctionType = Callable[..., ParamType]
IsLiteral = type[ParamType]
IsAnnotated = type[ParamType]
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

TypeOfType = object | GenericAlias | TypeAliasType | UnionType | TypeVar | str


class ArbitraryBaseModel(BaseModel):
    """Base model for arbitrary types.

    This model is used to allow arbitrary types in the models.
    """

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]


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


class FinalType(BaseModel):
    """Type of a Final type.

    Attributes:
        type_: The type of the Final type.
    """

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    type_: TypeOfType


class NotRequiredType(BaseModel):
    """Type of a NotRequired type.

    Attributes:
        type_: The type of the NotRequired type.
    """

    model_config = cfg_all_types  # pyright: ignore[reportUnannotatedClassAttribute]
    type_: TypeOfType


class ForwardRefType(BaseModel):
    """Type of a ForwardRef type.

    Attributes:
        type_: The type of the ForwardRef type.
    """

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


def get_annotation(param: Parameter | DocstringParameter) -> TypeOfType:
    """Get the annotation of a parameter.

    Args:
        param: The parameter to get the annotation from.

    Returns:
        The annotation of the parameter.
    """
    annotation = cast("ParamType | type", param.annotation)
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


class ActionWrongParamsError(Exception):
    """Error raised when the action is called with wrong parameters."""


class ActionParamValidationError(Exception):
    """Error raised when the action is called with wrong parameters.

    This errors should be raised when Pydantic rejects the input arguments.
    For now, the program will crash. Eventually, we'll want to catch it and
    enable the LLM to try to fix the input arguments.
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
    type_hint: str | ParamType

    # Optional attributes
    name: str | None = None
    type_hint_for_llm: str | None = None
    kind: ParamKind | None = None
    default_value: ParamType | None = None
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
                str(dv) if dv != Ellipsis else grey("<No default value>")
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

    raw_type_hint: str | ParamType
    description: str | None
    default_value: ParamType | None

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
    raw_type_hint: str | ParamType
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


class FunctionInfoFromDocstring(ArbitraryBaseModel):
    """Structured function info from docstring."""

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


class ReturnInfoFromSignature(ArbitraryBaseModel):
    """Information about a raw return parameter (according to the signature).

    Attributes:
        raw_type_hint: The raw type hint of the return parameter (for Pydantic).
        description: The description of the return parameter.
    """

    raw_type_hint: ParamType
    description: str | None

    @override
    def __str__(self) -> str:
        return str(
            ArgForPrint(
                type_hint=self.raw_type_hint,
                description=self.description,
                from_signature=True,
            )
        )


class ParamInfoFromSignature(ArbitraryBaseModel):
    """Information about a raw parameter (according to the signature).

    Attributes:
        raw_type_hint: The raw type hint of the parameter (for Pydantic).
        kind: The kind of the parameter.
        description: The description of the parameter.
        default_value: The default value of the parameter.
        is_required: Whether the parameter is required.
        json_serializable: Whether the parameter is JSON serializable.
    """

    kind: ParamKind
    raw_type_hint: ParamType
    description: str | None
    default_value: ParamType
    is_required: bool
    json_serializable: bool = False

    @override
    def __str__(self) -> str:
        return str(
            ArgForPrint(
                type_hint=self.raw_type_hint,
                kind=self.kind,
                default_value=self.default_value,
                is_required=self.is_required,
                description=self.description,
                from_signature=True,
                json_serializable=self.json_serializable,
            )
        )


class FunctionInfoFromSignature(ArbitraryBaseModel):
    """Structured function info from signature."""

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


class ReturnInfo(ArbitraryBaseModel):
    """Information about a return parameter.

    Attributes:
        type_hint: The type hint of the return parameter.
        type_hint_for_llm: The type hint of the return parameter for the LLM.
        description: The description of the return parameter.
    """

    type_hint: ParamType
    type_hint_for_llm: str
    description: str | None

    @override
    def __str__(self) -> str:
        return str(
            ArgForPrint(
                type_hint=self.type_hint,
                type_hint_for_llm=self.type_hint_for_llm,
                description=self.description,
            )
        )


class ParamInfo(ArbitraryBaseModel):
    """Information about a parameter.

    Attributes:
        type_hint: The raw type hint of the parameter.
        type_hint_for_llm: The type hint of the parameter for the LLM.
        kind: The kind of the parameter.
        description: The description of the parameter.
        default_value: The default value of the parameter.
        is_required: Whether the parameter is required.
        json_serializable: Whether the parameter can be serialized to JSON.
    """

    type_hint: ParamType
    type_hint_for_llm: str
    kind: ParamKind
    description: str | None
    default_value: ParamType
    is_required: bool
    json_serializable: bool | None = None

    @override
    def __str__(self) -> str:
        return str(
            ArgForPrint(
                type_hint=self.type_hint,
                type_hint_for_llm=self.type_hint_for_llm,
                kind=self.kind,
                description=self.description,
                default_value=self.default_value,
                is_required=self.is_required,
                json_serializable=self.json_serializable,
            )
        )


class FunctionInfo(ArbitraryBaseModel):
    """Structured function info.

    Attributes:
        fn_name: The name of the function.
        description: The description of the function.
        parameters: The parameters of the function.
        returns: The return parameter of the function. (Can be multiple)
    """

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
    json_schema: ModelMetaclass


# Pydantic JSON Schema types

JSONPrimitives = str | int | float | bool | None
JSONLevel1 = JSONPrimitives | dict[str, JSONPrimitives] | list[JSONPrimitives]
JSONLevel2 = JSONPrimitives | dict[str, JSONLevel1] | list[JSONLevel1]
JSONLevel3 = JSONPrimitives | dict[str, JSONLevel2] | list[JSONLevel2]
ConstJSONSchema = JSONPrimitives | dict[str, JSONLevel3] | list[JSONLevel3]


class NoExtraBaseModel(BaseModel):
    """Base model that forbids extra fields."""

    model_config = ConfigDict(extra="forbid")  # pyright: ignore[reportUnannotatedClassAttribute]


class IgnoreExtraBaseModel(BaseModel):
    """Base model that ignores extra fields."""

    model_config = ConfigDict(extra="ignore")  # pyright: ignore[reportUnannotatedClassAttribute]


class AnyPydanticJSON(NoExtraBaseModel):
    """Base model for any JSON schema."""

    title: str | None = None
    description: str | None = None


class StringPydanticJSON(NoExtraBaseModel):
    """Pydantic JSON schema for a string."""

    title: str | None = None
    description: str | None = None
    enum: list[str] | None = None
    default: str | None = None
    max_length: int | None = Field(None, alias="maxLength")
    min_length: int | None = Field(None, alias="minLength")
    pattern: str | None = None
    format: str | None = None
    type_: Literal["string"] = Field(alias="type")


class NumberPydanticJSON(NoExtraBaseModel):
    """Pydantic JSON schema for a number (int or float)."""

    title: str | None = None
    description: str | None = None
    enum: list[int | float] | None = None
    default: int | float | None = None
    type_: (
        Literal["number", "integer"]
        | tuple[Literal["number", "integer"], Literal["null"]]
    ) = Field(alias="type")
    exclusive_maximum: int | None = Field(None, alias="exclusiveMaximum")
    exclusive_minimum: int | None = Field(None, alias="exclusiveMinimum")
    maximum: int | float | None = None
    minimum: int | float | None = None


class BooleanPydanticJSON(NoExtraBaseModel):
    """Pydantic JSON schema for a boolean."""

    description: str | None = None
    default: bool | None = None
    title: str | None = None
    type_: Literal["boolean"] | tuple[Literal["boolean"], Literal["null"]] = (
        Field(alias="type")
    )


class ObjectPydanticJSON(NoExtraBaseModel):
    """Pydantic JSON schema for an object."""

    title: str | None = None
    type_: Literal["object"] = Field(alias="type")
    description: str | None = None
    properties: dict[str, "PropertyPydanticJSON"] | AnyPydanticJSON | None = (
        Field(AnyPydanticJSON())
    )
    additional_properties: "PropertyPydanticJSON | bool | None" = Field(
        None, alias="additionalProperties"
    )
    default: dict[str, ConstJSONSchema] | None = None
    required: list[str] | None = None


class ArrayPydanticJSON(NoExtraBaseModel):
    """Pydantic JSON schema for an array."""

    title: str | None = None
    description: str | None = None
    items: "PropertyPydanticJSON" = Field(AnyPydanticJSON())
    max_items: int | None = Field(None, alias="maxItems")
    min_items: int | None = Field(None, alias="minItems")
    prefix_items: list["PropertyPydanticJSON"] | None = Field(
        None, alias="prefixItems"
    )
    default: list[ConstJSONSchema] | None = None
    unique_items: bool | None = Field(None, alias="uniqueItems")
    type_: Literal["array"] = Field(alias="type")


class NullPydanticJSON(NoExtraBaseModel):
    """Pydantic JSON schema for a null value."""

    title: str | None = None
    description: str | None = None
    type_: Literal["null"] = Field("null", alias="type")


PropertyConstPydanticJSON = (
    Annotated[StringPydanticJSON, Tag("string")]
    | Annotated[ObjectPydanticJSON, Tag("object")]
    | Annotated[ArrayPydanticJSON, Tag("array")]
    | Annotated[NumberPydanticJSON, Tag("number")]
    | Annotated[NumberPydanticJSON, Tag("integer")]
    | Annotated[BooleanPydanticJSON, Tag("boolean")]
    | Annotated[NullPydanticJSON, Tag("null")]
    | Annotated[AnyPydanticJSON, Tag("any")]
)


class RefPydanticJSON(NoExtraBaseModel):
    """Pydantic JSON schema for a reference."""

    title: str | None = None
    description: str | None = None
    ref: str = Field(alias="$ref")
    default: ConstJSONSchema | None = None


class AnyOfPydanticJSON(NoExtraBaseModel):
    """Pydantic JSON schema for a union of types."""

    title: str | None = None
    description: str | None = None
    any_of: list["PropertyPydanticJSON"] = Field(alias="anyOf")
    default: ConstJSONSchema | None = None


def get_pyd_json_schema_type(v: dict[str, object] | BaseModel) -> str:  # noqa: PLR0911
    """Get the type of a PydJSONSchema object.

    JSONSchema objects generally have a 'type' element associated with
    them, but if they don't, it's generally a sign that they are a union
    (`anyOf`) or a reference (`$ref`). This function helps Pydantic
    determine which type of JSONSchema object it is.

    For more information, see the [Pydantic documentation on unions and
    discriminators](https://docs.pydantic.dev/2.10/concepts/unions/#discriminated-unions-with-callable-discriminator)

    Args:
        v (dict | BaseModel): The JSONSchema object.

    Returns:
        str: The tag of the Pydantic JSONSchema object.
    """
    if isinstance(v, dict):
        if "anyOf" in v:
            return "anyOf"
        if "$ref" in v:
            return "ref"
        type_val_dict: list[str] | tuple[str] | str = cast(
            "list[str] | tuple[str] | str", v.get("type", "any")
        )
        # In practice, Pydantic never returns a JSON Schema where `type` is
        # a list or a tuple, but rather uses `anyOf` for that. So this
        # shouldn't happen.
        if isinstance(type_val_dict, list | tuple):  # pragma: no cover
            return type_val_dict[0]
        return type_val_dict

    if getattr(v, "any_of", None):
        return "anyOf"
    if getattr(v, "ref", None):
        return "ref"
    type_val: list[str] | tuple[str] | str = getattr(v, "type_", "any")
    if isinstance(type_val, list | tuple):
        return type_val[0]
    return type_val


PropertyPydanticJSON = Annotated[
    Annotated[AnyOfPydanticJSON, Tag("anyOf")]
    | PropertyConstPydanticJSON
    | Annotated[RefPydanticJSON, Tag("ref")],
    Discriminator(get_pyd_json_schema_type),
]


class PydanticJSONSchema(NoExtraBaseModel):
    """Pydantic JSON schema.

    This should be what Pydantic returns with `model_json_schema()`.
    """

    properties: dict[str, PropertyPydanticJSON]
    required: list[str] | None = None
    title: str
    description: str | None = None
    type_: str = Field(alias="type")
    defs: dict[str, "PropertyPydanticJSON"] | None = Field(None, alias="$defs")


class OpenAIJSONSchemaParameters(IgnoreExtraBaseModel):
    """OpenAI JSON schema for function parameters (lenient mode)."""

    properties: dict[str, PropertyPydanticJSON]
    required: list[str] | None = None
    type_: str = Field(alias="type")
    defs: dict[str, "PropertyPydanticJSON"] | None = Field(None, alias="$defs")


class OpenAIJSONSchema(NoExtraBaseModel):
    """OpenAI JSON schema for functions (lenient mode).

    This represents an individual function.
    """

    name: str
    description: str | None
    parameters: OpenAIJSONSchemaParameters
    strict: bool = False


class ArrayOpenAIStrictJSON(NoExtraBaseModel):
    """OpenAI JSON schema for an array (strict mode)."""

    title: str | None = None
    description: str | None = None
    items: "PropertyOpenAIStrictJSON"
    type_: Literal["array"] | tuple[Literal["array"], Literal["null"]] = Field(
        alias="type"
    )
    # maxItems, minItems, prefixItems, uniqueItems, default is not allowed
    # in OpenAI strict mode


class StringOpenAIStrictJSON(NoExtraBaseModel):
    """OpenAI JSON schema for a string (strict mode)."""

    title: str | None = None
    description: str | None = None
    enum: list[str] | None = None
    type_: Literal["string"] | tuple[Literal["string"], Literal["null"]] = (
        Field(alias="type")
    )
    # format, pattern, default are not allowed in OpenAI strict mode


class ObjectOpenAIStrictJSON(NoExtraBaseModel):
    """OpenAI JSON schema for an object (strict mode)."""

    title: str | None = None
    type_: Literal["object"] | tuple[Literal["object"], Literal["null"]] = (
        Field(alias="type")
    )
    description: str | None = None
    properties: dict[str, "PropertyOpenAIStrictJSON"]
    additional_properties: "PropertyOpenAIStrictJSON | bool | None" = Field(
        None, alias="additionalProperties"
    )
    required: list[str] | None = None
    # default is not allowed in OpenAI strict mode


class NumberOpenAIStrictJSON(NoExtraBaseModel):
    """OpenAI JSON schema for a number (strict mode)."""

    title: str | None = None
    description: str | None = None
    enum: list[int | float] | None = None
    type_: (
        Literal["number", "integer"]
        | tuple[Literal["number", "integer"], Literal["null"]]
    ) = Field(alias="type")
    # exclusiveMaximum, exclusiveMinimum, maximum, minimum, default
    # are not allowed in OpenAI strict mode


BooleanOpenAIStrictJSON = BooleanPydanticJSON
NullOpenAIStrictJSON = NullPydanticJSON

PropertyConstOpenAIStrictJSON = (
    Annotated[StringOpenAIStrictJSON, Tag("string")]
    | Annotated[ObjectOpenAIStrictJSON, Tag("object")]
    | Annotated[ArrayOpenAIStrictJSON, Tag("array")]
    | Annotated[NumberOpenAIStrictJSON, Tag("number")]
    | Annotated[NumberOpenAIStrictJSON, Tag("integer")]
    | Annotated[BooleanOpenAIStrictJSON, Tag("boolean")]
    | Annotated[NullOpenAIStrictJSON, Tag("null")]
    | Annotated[AnyPydanticJSON, Tag("any")]
)


class RefOpenAIStrictJSON(NoExtraBaseModel):
    """OpenAI JSON schema for a reference (strict mode)."""

    ref: str = Field(alias="$ref")


class AnyOfOpenAIStrictJSON(NoExtraBaseModel):
    """OpenAI JSON schema for a union of types (strict mode)."""

    title: str | None = None
    description: str | None = None
    any_of: list["PropertyOpenAIStrictJSON"] = Field(alias="anyOf")
    # default is not allowed in OpenAI strict schemas for anyOf


PropertyOpenAIStrictJSON = Annotated[
    Annotated[AnyOfOpenAIStrictJSON, Tag("anyOf")]
    | PropertyConstOpenAIStrictJSON
    | Annotated[RefOpenAIStrictJSON, Tag("ref")],
    Discriminator(get_pyd_json_schema_type),
]


class OpenAIJSONStrictSchemaParameters(IgnoreExtraBaseModel):
    """OpenAI JSON schema for function parameters (strict mode)."""

    properties: dict[str, PropertyOpenAIStrictJSON]
    required: list[str] | None = None
    type_: Literal["object"] = Field("object", alias="type")
    defs: dict[str, "PropertyOpenAIStrictJSON"] | None = Field(
        None, alias="$defs"
    )
    additional_properties: Literal[False] = Field(alias="additionalProperties")


class OpenAIJSONStrictSchema(NoExtraBaseModel):
    """OpenAI JSON schema for functions (strict mode)."""

    name: str
    description: str | None
    parameters: OpenAIJSONStrictSchemaParameters
    strict: Literal[True]
