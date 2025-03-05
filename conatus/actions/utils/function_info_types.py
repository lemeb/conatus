"""Types used in the actions module."""

import enum
import sys
from collections import OrderedDict
from dataclasses import dataclass
from typing import (
    cast,
)

from pydantic import ConfigDict, Field
from pydantic._internal._model_construction import ModelMetaclass
from pydantic.fields import FieldInfo

from conatus._types import ParamType, TypeOfType
from conatus.utils.common_types import ArbitraryBaseModel
from conatus.utils.printshop import blue, green, grey

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


PRINT_TYPE_OF_TYPE = True

# TODO(lemeb): Refactor all of this and clean up TypeOfType
# CTUS-46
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


class ArgForPrint(ArbitraryBaseModel):
    """Argument for pretty printing (works for both parameters and returns).

    Attributes:
        type_hint: The type hint of the argument.
        description: The description of the argument.
        name: The name of the argument.
        kind: The kind of the argument.
        default_value: The default value of the argument.
        is_required: Whether the argument is required.
        is_json_serializable: Whether the argument is JSON serializable.
        json_serializable_subtype: The subtype of the argument that is JSON
            serializable.
    """

    # Mandatory attributes
    description: str | None
    type_hint: str | TypeOfType

    # Optional attributes
    name: str | None = None
    type_hint_for_llm: str | None = None
    kind: ParamKind | None = None
    default_value: ParamType | None = None
    is_required: bool | None = None
    is_json_serializable: bool | None = None
    json_serializable_subtype: TypeOfType = Field(default_factory=lambda: ...)  # pyright: ignore[reportAny]

    # Flags
    from_signature: bool = False

    def pretty_print(self, *, colors: bool = True) -> str:
        """Returns the pretty print string of the argument.

        Args:
            colors: Whether to use colors in the output. Defaults to True.

        Returns:
            The pretty print of the argument.
        """
        repr_str: str = ""
        json_ok = ""
        if self.name:
            repr_str += f"- {blue('Name', colors=colors)}: {self.name}\n"

        if self.is_json_serializable is not None:
            json_ok = " " + (
                ("(" + green("JSON OK", colors=colors) + ")")
                if self.is_json_serializable
                else ("(" + grey("Not JSON OK", colors=colors) + ")")
            )
        if self.json_serializable_subtype != ...:
            json_ok += grey(
                f"\n-- JSON-serializable subtype: "
                f"{self.json_serializable_subtype}",
                colors=colors,
            )

        desc = self.description or grey("<No description>", colors=colors)
        fa = " (if in Annotated)" if self.from_signature else ""
        repr_str += f"- {blue('Description' + fa, colors=colors)}: {desc}\n"
        th = cast("type", self.type_hint)
        type_hint, type_type_hint = str(th), str(type(th))
        repr_str += f"- {blue('Type hint', colors=colors)}: "
        repr_str += f"{type_hint}{json_ok}\n"
        repr_str += (
            grey(f"-- Type of type hint: {type_type_hint}", colors=colors)
            + "\n"
            if PRINT_TYPE_OF_TYPE
            else ""
        )

        if self.type_hint_for_llm:
            repr_str += (
                f"- {blue('Type hint shown to the LLM', colors=colors)}: "
                f"'{self.type_hint_for_llm}'\n"
            )
        if self.is_required is not None:
            repr_str += f"- {blue('Required', colors=colors)}:"
            repr_str += f" {self.is_required}\n"
        if self.kind:
            repr_str += f"- {blue('Kind of parameter', colors=colors)}: "
            repr_str += f"{self.kind}\n"
        if dv := self.default_value:
            default_value = (
                str(dv)
                if dv != Ellipsis
                else grey("<No default value>", colors=colors)
            )
            repr_str += f"- {blue('Default value', colors=colors)}: "
            repr_str += f"{default_value}\n"
        return repr_str


class ParamInfoFromDocstring(ArbitraryBaseModel):
    """Information about a raw parameter (according to the docstring).

    Attributes:
        raw_type_hint: The type hint of the parameter.
        description: The description of the parameter.
        default_value: The default value of the parameter.
    """

    raw_type_hint: str | TypeOfType
    description: str | None
    default_value: ParamType | None

    def pretty_print(self, *, colors: bool = True) -> str:
        """Returns the pretty print string of the parameter.

        Args:
            colors: Whether to use colors in the output. Defaults to True.

        Returns:
            The pretty print of the parameter.
        """
        return ArgForPrint(
            type_hint=self.raw_type_hint,
            description=self.description,
            default_value=self.default_value,
        ).pretty_print(colors=colors)

    @override
    def __str__(self) -> str:
        return self.pretty_print(colors=False)  # pragma: no cover


class ReturnInfoFromDocstring(ArbitraryBaseModel):
    """Information about a raw return parameter (according to the docstring).

    Attributes:
        name: The name of the return parameter.
        raw_type_hint: The type hint of the return parameter.
        description: The description of the return parameter.
    """

    name: str | None
    raw_type_hint: str | TypeOfType
    description: str | None

    def pretty_print(self, *, colors: bool = True) -> str:
        """Returns the pretty print string of the return parameter.

        Args:
            colors: Whether to use colors in the output. Defaults to True.

        Returns:
            The pretty print of the return parameter.
        """
        return ArgForPrint(
            name=self.name,
            type_hint=self.raw_type_hint,
            description=self.description,
        ).pretty_print(colors=colors)

    @override
    def __str__(self) -> str:
        return self.pretty_print(colors=False)  # pragma: no cover


class FunctionInfoFromDocstring(ArbitraryBaseModel):
    """Structured function info from docstring.

    Attributes:
        description: The description of the function.
        parameters: The parameters of the function.
        returns: The return parameters of the function. (Can be multiple)
    """

    description: str | None
    parameters: OrderedDict[str, ParamInfoFromDocstring]
    returns: list[ReturnInfoFromDocstring]

    def pretty_print(self, *, colors: bool = True) -> str:
        """Returns the pretty print string of the function info.

        Args:
            colors: Whether to use colors in the output.

        Returns:
            The pretty print of the function info.
        """
        repr_str = "Function info (inferred from docstring):\n"
        if len(self.parameters) == 0:
            repr_str += grey("  - No parameter information\n", colors=colors)
        for param_name, param_info in self.parameters.items():
            repr_str += (
                f"  - {green('Parameter ' + param_name, colors=colors)}:\n"
            )
            repr_str += add_indentation(
                param_info.pretty_print(colors=colors), 4
            )
        if len(self.returns) == 0:
            repr_str += grey("  - No return information\n", colors=colors)
        for i, return_info in enumerate(self.returns):
            repr_str += f"  - {green('Return #' + str(i), colors=colors)}:\n"
            repr_str += add_indentation(
                return_info.pretty_print(colors=colors), 4
            )
        return repr_str

    @override
    def __str__(self) -> str:
        return self.pretty_print(colors=False)


class ReturnInfoFromSignature(ArbitraryBaseModel):
    """Information about a raw return parameter (according to the signature).

    Attributes:
        raw_type_hint: The raw type hint of the return parameter (for Pydantic).
        description: The description of the return parameter.
    """

    raw_type_hint: TypeOfType
    description: str | None

    def pretty_print(self, *, colors: bool = True) -> str:
        """Returns the pretty print string of the function info.

        Args:
            colors: Whether to use colors in the output.

        Returns:
            The pretty print of the function info.
        """
        return ArgForPrint(
            type_hint=self.raw_type_hint,
            description=self.description,
            from_signature=True,
        ).pretty_print(colors=colors)

    @override
    def __str__(self) -> str:
        return self.pretty_print(colors=False)  # pragma: no cover


class ParamInfoFromSignature(ArbitraryBaseModel):
    """Information about a raw parameter (according to the signature).

    Attributes:
        raw_type_hint: The raw type hint of the parameter (for Pydantic).
        kind: The kind of the parameter.
        description: The description of the parameter.
        default_value: The default value of the parameter.
        is_required: Whether the parameter is required.
        is_json_serializable: Whether the parameter is JSON serializable.
        json_serializable_subtype: The subtype of the parameter that is JSON
            serializable.
    """

    kind: ParamKind
    raw_type_hint: TypeOfType
    description: str | None
    default_value: ParamType
    is_required: bool
    is_json_serializable: bool = False
    json_serializable_subtype: TypeOfType = ...

    def pretty_print(self, *, colors: bool = True) -> str:
        """Returns the pretty print string of the parameter.

        Args:
            colors: Whether to use colors in the output.

        Returns:
            The pretty print of the parameter.
        """
        return ArgForPrint(
            type_hint=self.raw_type_hint,
            kind=self.kind,
            default_value=self.default_value,
            is_required=self.is_required,
            description=self.description,
            from_signature=True,
            is_json_serializable=self.is_json_serializable,
            json_serializable_subtype=self.json_serializable_subtype,
        ).pretty_print(colors=colors)

    @override
    def __str__(self) -> str:
        return self.pretty_print(colors=False)  # pragma: no cover


class FunctionInfoFromSignature(ArbitraryBaseModel):
    """Structured function info from signature.

    Attributes:
        parameters: The parameters of the function.
        returns: The return parameter of the function.
    """

    parameters: OrderedDict[str, ParamInfoFromSignature]
    returns: ReturnInfoFromSignature

    def pretty_print(self, *, colors: bool = True) -> str:
        """Returns the pretty print string of the function info.

        Args:
            colors: Whether to use colors in the output.

        Returns:
            The pretty print of the function info.
        """
        repr_str = "Function info (inferred from signature):\n"
        if len(self.parameters) == 0:
            repr_str += grey("  - No parameter information\n", colors=colors)
        for param_name, param_info in self.parameters.items():
            repr_str += f"  - {green('Parameter ' + param_name, colors=colors)}"
            repr_str += ":\n"
            repr_str += add_indentation(
                param_info.pretty_print(colors=colors), 4
            )
        repr_str += f"  - {green('Returns', colors=colors)}:\n"
        repr_str += add_indentation(self.returns.pretty_print(colors=colors), 4)
        return repr_str

    @override
    def __str__(self) -> str:
        return self.pretty_print(colors=False)


class ReturnInfo(ArbitraryBaseModel):
    """Information about a return parameter.

    Attributes:
        type_hint: The type hint of the return parameter.
        type_hint_for_llm: The type hint of the return parameter for the LLM.
        description: The description of the return parameter.
    """

    type_hint: TypeOfType
    type_hint_for_llm: str
    description: str | None

    def pretty_print(self, *, colors: bool = True) -> str:
        """Returns the pretty print string of the return parameter.

        Args:
            colors: Whether to use colors in the output.

        Returns:
            The pretty print of the return parameter.
        """
        return ArgForPrint(
            type_hint=self.type_hint,
            type_hint_for_llm=self.type_hint_for_llm,
            description=self.description,
        ).pretty_print(colors=colors)

    @override
    def __str__(self) -> str:
        return self.pretty_print(colors=False)  # pragma: no cover


class ParamInfo(ArbitraryBaseModel):
    """Information about a parameter.

    Attributes:
        type_hint: The raw type hint of the parameter.
        type_hint_for_llm: The type hint of the parameter for the LLM.
        kind: The kind of the parameter.
        description: The description of the parameter.
        default_value: The default value of the parameter.
        is_required: Whether the parameter is required.
        is_json_serializable: Whether the parameter can be serialized to JSON.
        json_serializable_subtype: The subtype of the parameter that can be
            serialized to JSON.
    """

    type_hint: TypeOfType
    type_hint_for_llm: str
    kind: ParamKind
    description: str | None
    default_value: ParamType
    is_required: bool
    is_json_serializable: bool = False
    json_serializable_subtype: TypeOfType = ...

    def pretty_print(self, *, colors: bool = True) -> str:
        """Returns the pretty print string of the parameter.

        Args:
            colors: Whether to use colors in the output.

        Returns:
            The pretty print of the parameter.
        """
        return ArgForPrint(
            type_hint=self.type_hint,
            type_hint_for_llm=self.type_hint_for_llm,
            kind=self.kind,
            description=self.description,
            default_value=self.default_value,
            is_required=self.is_required,
            is_json_serializable=self.is_json_serializable,
            json_serializable_subtype=self.json_serializable_subtype,
        ).pretty_print(colors=colors)

    @override
    def __str__(self) -> str:
        return self.pretty_print(colors=False)  # pragma: no cover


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

    def pretty_print(self, *, colors: bool = True) -> str:
        """Returns the pretty print string of the function info.

        Args:
            colors: Whether to use colors in the output.

        Returns:
            The pretty print of the function info.
        """
        repr_str = "Function info:\n"
        repr_str += f"- {green('Name', colors=colors)}: '{self.fn_name}'\n"
        repr_str += f"- {green('Description', colors=colors)}: "
        repr_str += f"'{self.description}'\n"
        if len(self.parameters) == 0:
            repr_str += grey("  - No parameter information\n", colors=colors)
        for param_name, param_info in self.parameters.items():
            repr_str += "  - "
            repr_str += f"{green('Parameter ' + param_name, colors=colors)}:\n"
            repr_str += add_indentation(
                param_info.pretty_print(colors=colors), 4
            )
        if isinstance(self.returns, list):
            for i, return_info in enumerate(self.returns):
                repr_str += "  - "
                repr_str += f"{green('Return ' + str(i), colors=colors)}:\n"
                repr_str += add_indentation(
                    return_info.pretty_print(colors=colors), 4
                )
        else:
            repr_str += "  - "
            repr_str += f"{green('Returns', colors=colors)}:\n"
            repr_str += add_indentation(
                self.returns.pretty_print(colors=colors), 4
            )
        return repr_str

    @override
    def __str__(self) -> str:
        return self.pretty_print(colors=False)


# Default values
NO_DESC = "<No description>"


@dataclass
class FunctionPydanticModels:
    """Pydantic models for the function info."""

    input_model: ModelMetaclass
    """Pydantic model for the input of the function.

    This model is used to perform type checking of the input parameters.
    """

    output_model: ModelMetaclass | None
    """Pydantic model for the output of the function.

    This model is used to perform type checking of the output parameters.
    """

    json_schema: ModelMetaclass
    """Pydantic model for the JSON schema of the function.

    The main difference with `input_model` is that this model is meant
    to be regenerated at runtime depending on the runtime variables. It
    is also used to generate the OpenAI JSON schema of the action.
    """

    all_fields: dict[str, tuple[type, FieldInfo]]
    """All fields of the function.

    The keys are the names of the fields, and the values are tuples of the type
    of the field and the `FieldInfo` instance. We use this internally to
    create the `input_model`.

    This is mostly useful at agent runtime, when we can build a big Pydantic
    model of all the parameters of all the actions, which we can then use
    to check the compatibility of runtime variables.
    """
