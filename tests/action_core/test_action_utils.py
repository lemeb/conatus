"""Testing various utility functions in the action module."""

import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from inspect import signature
from types import NoneType
from typing import (
    Annotated,
    ClassVar,
    Final,
    Literal,
)

import pytest
from pydantic import BaseModel

from conatus import action
from conatus.actions.utils.docstring import info_from_docstring
from conatus.actions.utils.function_info_types import (
    ParamKind,
    add_indentation,
)
from conatus.actions.utils.schema_extraction import (
    extract_function_info,
    info_from_signature,
)
from conatus.actions.utils.type_hint_handling import (
    AnnotatedType,
    ClassVarType,
    FinalType,
    LiteralType,
    NotRequiredType,
    get_restricted_annotation,
    is_json_serializable_type,
    process_typehint,
)
from tests.fixtures.raw_functions import (
    ambiguous_none,  # pyright: ignore[reportUnknownVariableType]
    empty_fn,
    simple_func_1,  # pyright: ignore[reportUnknownVariableType]
)

if sys.version_info >= (3, 11):
    from typing import NotRequired, Required
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        NotRequired,
        Required,
    )


# TODO(lemeb): Finish the tests for the __repr__ and __str__ of the types
# etc. But maybe we should wait until we're finished with it to properly do so.
# CTUS-41

# Tests for is_json_serializable_type
# We're interested in testing the cases not covered by `raw_functions`
# as indicated by coverage.py.


def test_json_serializable_pydantic_base_model() -> None:
    class PydanticModel(BaseModel):
        name: str
        age: int

    assert is_json_serializable_type(PydanticModel)[0]


def test_non_json_serializable_pydantic_base_model() -> None:
    class PydanticModel(BaseModel):
        name: Callable[[str], str]
        age: int

    assert not is_json_serializable_type(PydanticModel)[0]


def test_non_json_serializable_dataclass() -> None:
    @dataclass
    class WrongDataClass:
        name: Callable[[str], str]
        age: int

    assert not is_json_serializable_type(WrongDataClass)[0]


def test_bare_dict_for_json_serialization() -> None:
    assert is_json_serializable_type(dict)[0]


def test_dict_with_weird_key_type_for_json_serialization() -> None:
    assert is_json_serializable_type(dict[bool, str])[0]


def test_bare_annotated_for_json_serialization() -> None:
    assert not is_json_serializable_type(Annotated)[0]


def test_required_type_for_json_serialization() -> None:
    assert is_json_serializable_type(Required[int])[0]


def test_notrequired_type_for_json_serialization() -> None:
    assert is_json_serializable_type(NotRequired[str])[0]


def test_param_kind_str() -> None:
    """Testing the __str__ and __repr__ are correct."""
    assert str(ParamKind.POSITIONAL_OR_KEYWORD) == "POSITIONAL_OR_KEYWORD (1)"
    assert str(ParamKind.VAR_POSITIONAL) == "VAR_POSITIONAL (2)"
    assert str(ParamKind.KEYWORD_ONLY) == "KEYWORD_ONLY (3)"


def test_annotated_type() -> None:
    # Create an Annotated type with some metadata
    original = Annotated[str, "metadata"]
    result = get_restricted_annotation(original)

    assert isinstance(result, AnnotatedType)
    assert result.metadata == ("metadata",)


def test_literal_type() -> None:
    # Test with a Literal type containing multiple values
    original = Literal["red", "blue", "green"]
    result = get_restricted_annotation(original)

    assert isinstance(result, LiteralType)
    assert result.values == ["red", "blue", "green"]


def test_classvar_type() -> None:
    # Test with a ClassVar containing an int
    original = ClassVar[int]
    result = get_restricted_annotation(original)

    assert isinstance(result, ClassVarType)
    assert result.type_ is int


def test_final_type() -> None:
    # Test with a Final type containing a string
    original = Final[str]
    result = get_restricted_annotation(original)

    assert isinstance(result, FinalType)
    assert result.type_ is str


def test_not_required_type() -> None:
    # Test with a NotRequired type containing a float
    original = NotRequired[float]
    result = get_restricted_annotation(original)

    assert type(result) is NotRequiredType
    assert result.type_ is float


def test_non_special_type() -> None:
    # Test with a regular type that shouldn't be converted
    original = str
    result = get_restricted_annotation(original)

    assert result is original


def test_nested_types() -> None:
    # Test with nested special types
    original = Final[Annotated[int, "Something"]]
    result = get_restricted_annotation(original)

    assert isinstance(result, FinalType)
    assert type(result.type_) is AnnotatedType
    assert isinstance(result.type_, AnnotatedType)


@pytest.mark.parametrize("type_hint", [int, str, float, list, dict, set, tuple])
def test_basic_types_unchanged(type_hint: type) -> None:
    # Test that basic types remain unchanged
    result = get_restricted_annotation(type_hint)
    assert result is type_hint


if sys.version_info >= (3, 11):
    any_form = "_AnyMeta"
else:  # pragma: no cover
    any_form = "_SpecialForm"  # pyright: ignore[reportUnreachable]


@pytest.fixture
def info_from_ds_simple_func_1() -> str:
    return (
        "Function info (inferred from docstring):\n  - \x1b[92mParameter "
        "required_pos\x1b[0m:\n    - \x1b[94mDescription\x1b[0m: Required"
        " input value (should be float but isn't typed)\n    - \x1b[94mType"
        " hint\x1b[0m: typing.Any\n    \x1b[90m-- Type of type hint: <class"
        f" 'typing.{any_form}'>\x1b[0m\n    - \x1b[94mDefault value\x1b[0m:"
        " \x1b[90m<No default value>\x1b[0m\n  - \x1b[92mParameter"
        " pos_or_kw\x1b[0m:\n    - \x1b[94mDescription\x1b[0m: A string to"
        " process\n    - \x1b[94mType hint\x1b[0m: str\n    \x1b[90m-- Type"
        " of type hint: <class 'str'>\x1b[0m\n    - \x1b[94mDefault"
        " value\x1b[0m: \x1b[90m<No default value>\x1b[0m\n  -"
        " \x1b[92mParameter numbers\x1b[0m:\n    -"
        " \x1b[94mDescription\x1b[0m: A list of numbers to process\n    -"
        " \x1b[94mType hint\x1b[0m: list\n    \x1b[90m-- Type of type hint:"
        " <class 'str'>\x1b[0m\n    - \x1b[94mDefault value\x1b[0m:"
        " \x1b[90m<No default value>\x1b[0m\n  - \x1b[92mParameter"
        " kw_only\x1b[0m:\n    - \x1b[94mDescription\x1b[0m: A keyword-only"
        " parameter\n    - \x1b[94mType hint\x1b[0m: bool\n    \x1b[90m--"
        " Type of type hint: <class 'str'>\x1b[0m\n    - \x1b[94mDefault"
        " value\x1b[0m: 42\n  - \x1b[92mParameter extra\x1b[0m:\n    -"
        " \x1b[94mDescription\x1b[0m: Extra keyword arguments\n    -"
        " \x1b[94mType hint\x1b[0m: dict\n    \x1b[90m-- Type of type hint:"
        " <class 'str'>\x1b[0m\n    - \x1b[94mDefault value\x1b[0m:"
        " \x1b[90m<No default value>\x1b[0m\n  - \x1b[92mReturn #0\x1b[0m:\n"
        "    - \x1b[94mName\x1b[0m: list\n    - \x1b[94mDescription\x1b[0m:"
        " Combined list of all positional inputs\n    - \x1b[94mType"
        " hint\x1b[0m: None\n    \x1b[90m-- Type of type hint: <class"
        " 'NoneType'>\x1b[0m\n  - \x1b[92mReturn #1\x1b[0m:\n    -"
        " \x1b[94mName\x1b[0m: keywords\n    - \x1b[94mDescription\x1b[0m:"
        " Processed keyword arguments\n    - \x1b[94mType hint\x1b[0m:"
        " dict\n    \x1b[90m-- Type of type hint: <class 'str'>\x1b[0m\n"
    )


@pytest.fixture
def info_from_sig_simple_func_1() -> str:
    return (
        "Function info (inferred from signature):\n  - \x1b[92mParameter "
        "required_pos\x1b[0m:\n    - \x1b[94mDescription (if in Annotated)"
        "\x1b[0m: \x1b[90m<No description>\x1b[0m\n    - \x1b[94mType hint"
        "\x1b[0m: typing.Any (\x1b[92mJSON OK\x1b[0m)\x1b[90m\n    -- "
        "JSON-serializable subtype: typing.Any\x1b[0m\n    \x1b[90m-- "
        f"Type of type hint: <class 'typing.{any_form}'>\x1b[0m\n    - "
        "\x1b[94mRequired\x1b[0m: True\n    - \x1b[94mDefault value\x1b[0m: "
        "\x1b[90m<No default value>\x1b[0m\n  - \x1b[92mParameter pos_or_kw\x1b"
        "[0m:\n    - \x1b[94mDescription (if in Annotated)\x1b[0m: A string to "
        "process.\n    - \x1b[94mType hint\x1b[0m: typing.Annotated[str, "
        "'A string to process.'] (\x1b[92mJSON OK\x1b[0m)\x1b[90m\n    -- "
        "JSON-serializable subtype: <class 'str'>\x1b[0m\n    \x1b[90m-- "
        "Type of type hint: <class 'typing._AnnotatedAlias'>\x1b[0m\n    "
        "- \x1b[94mRequired\x1b[0m: True\n    - \x1b[94mKind of parameter"
        "\x1b[0m: POSITIONAL_OR_KEYWORD (1)\n    - \x1b[94mDefault value"
        "\x1b[0m: \x1b[90m<No default value>\x1b[0m\n  - \x1b[92mParameter "
        "numbers\x1b[0m:\n    - \x1b[94mDescription (if in Annotated)\x1b"
        "[0m: \x1b[90m<No description>"
        "\x1b[0m\n    - \x1b[94mType hint\x1b[0m: typing.Any (\x1b[92mJSON "
        "OK\x1b[0m)\x1b[90m\n    -- JSON-serializable subtype: typing.Any"
        f"\x1b[0m\n    \x1b[90m-- Type of type hint: <class 'typing.{any_form}"
        "'>"
        "\x1b[0m\n    - \x1b[94mRequired\x1b[0m: False\n    - \x1b[94mKind "
        "of parameter\x1b[0m: VAR_POSITIONAL (2)\n    - \x1b[94mDefault "
        "value\x1b[0m: \x1b[90m<No default value>\x1b[0m\n  - \x1b[92mParameter"
        " kw_only\x1b[0m:\n    - \x1b[94mDescription (if in Annotated)\x1b[0m"
        ": \x1b[90m<No description>\x1b[0m\n    - \x1b[94mType hint\x1b[0m:"
        " <class 'int'> (\x1b[92mJSON OK\x1b[0m)\x1b[90m\n    -- "
        "JSON-serializable subtype: "
        "<class 'int'>\x1b[0m\n    \x1b[90m-- Type of type"
        " hint: <class 'type'>\x1b[0m\n    - \x1b[94mRequired\x1b[0m: False"
        "\n    - \x1b[94mKind of parameter\x1b[0m: KEYWORD_ONLY (3)\n    - "
        "\x1b[94mDefault value\x1b[0m: 42\n  - \x1b[92mParameter extra\x1b["
        "0m:\n    - \x1b[94mDescription (if in Annotated)\x1b[0m: \x1b[90m<"
        "No description>\x1b[0m\n    - \x1b[94mType hint\x1b[0m: typing.Any"
        " (\x1b[92mJSON OK\x1b[0m)\x1b[90m\n    -- JSON-serializable "
        "subtype: typing.Any\x1b[0m\n    \x1b[90m--"
        " Type of type hint: <class 'ty"
        f"ping.{any_form}'>\x1b[0m\n    - \x1b[94mRequired\x1b[0m: False\n    "
        "- \x1b[94mKind of parameter\x1b[0m: VAR_KEYWORD (4)\n    - \x1b[9"
        "4mDefault value\x1b[0m: \x1b[90m<No default value>\x1b[0m\n  - \x1b"
        "[92mReturns\x1b[0m:\n    - \x1b[94mDescription (if in Annotated"
        ")\x1b[0m: \x1b[90m<No description>\x1b[0m\n    - \x1b[94mType h"
        "int\x1b[0m: tuple[list, dict]\n    \x1b[90m-- Type of type hint:"
        " <class 'types.GenericAlias'>\x1b[0m\n"
    )


@pytest.fixture
def function_info_simple_func_1() -> str:
    return (
        "Function info:\n- \x1b[92mName\x1b[0m: 'simple_func_1'\n- "
        "\x1b[92mDescription\x1b[0m: 'Processes input data and returns "
        "processed results.'\n  - \x1b[92mParameter required_pos\x1b[0m:\n    -"
        " \x1b[94mDescription\x1b[0m: Required input value (should be float"
        " but isn't typed)"
        "\n    - \x1b[94mType hint\x1b[0m: typing.Any "
        "(\x1b[92mJSON OK\x1b[0m)\x1b"
        "[90m\n "
        "   -- JSON-serializable subtype: typing.Any\x1b[0m\n    \x1b[90m-- "
        f"Type of type hint: <class 'typing.{any_form}'>\x1b[0m\n  "
        "  - \x1b[94mType "
        "hint shown to the LLM\x1b[0m: 'Any'\n  "
        "  - \x1b[94mRequired\x1b[0m: True"
        "\n    - \x1b[94mDefault value\x1b[0m:"
        " \x1b[90m<No default value>\x1b[0m\n"
        "  - \x1b[92mParameter pos_or_kw\x1b[0m:\n  "
        "  - \x1b[94mDescription\x1b[0m:"
        " A string to process.\n    - \x1b[94mType hint\x1b[0m: "
        "typing.Annotated[str, 'A string to process.'] (\x1b[92mJSON OK\x1b[0m)"
        "\x1b[90m\n    -- JSON-serializable subtype: <class 'str'>\x1b[0m\n    "
        "\x1b[90m-- Type of type hint: <class "
        "'typing._AnnotatedAlias'>\x1b[0m\n  "
        "  - \x1b[94mType hint shown to the LLM\x1b[0m: 'str'\n    -"
        " \x1b[94mRequired\x1b[0m: True\n   "
        " - \x1b[94mKind of parameter\x1b[0m: POSITIONAL_OR_KEYWORD (1)\n  "
        "  - \x1b[94mDefault value\x1b[0m: "
        "\x1b[90m<No default value>\x1b[0m\n  -"
        " \x1b[92mParameter numbers\x1b[0m:\n    - \x1b[94mDescription\x1b[0m:"
        " A list of numbers to process\n    - \x1b[94mType hint\x1b[0m:"
        " typing.Any (\x1b[92mJSON OK\x1b[0m)\x1b[90m\n    -- JSON-serializable"
        " subtype: typing.Any\x1b[0m\n    \x1b[90m-- Type of type hint: <class "
        f"'typing.{any_form}'>\x1b[0m\n    - \x1b[94mType hint shown to the LLM"
        "\x1b[0m: 'Any'\n    - \x1b[94mRequired\x1b[0m: False\n   "
        " - \x1b[94mKind"
        " of parameter\x1b[0m: VAR_POSITIONAL (2)\n    - \x1b[94mDefault value"
        "\x1b[0m: \x1b[90m<No default value>\x1b[0m\n  - \x1b[92mParameter "
        "kw_only\x1b[0m:\n    - \x1b[94mDescription\x1b[0m: A keyword-only "
        "parameter\n    - \x1b[94mType hint\x1b[0m: <class 'int'>"
        " (\x1b[92mJSON OK\x1b[0m)\x1b[90m\n    -- JSON-serializable subtype:"
        " <class 'int'>\x1b[0m\n    \x1b[90m-- "
        "Type of type hint: <class 'type'>"
        "\x1b[0m\n    - \x1b[94mType hint shown to the LLM\x1b[0m: 'int'\n   "
        " - \x1b[94mRequired\x1b[0m: False\n    - \x1b[94mKind of parameter\x1b"
        "[0m: KEYWORD_ONLY (3)\n    - \x1b[94mDefault value\x1b[0m: 42\n  -"
        " \x1b[92mParameter extra\x1b[0m:\n    - \x1b[94mDescription\x1b[0m: "
        "Extra keyword arguments\n    - \x1b[94mType hint\x1b[0m:"
        " typing.Any (\x1b[92mJSON OK\x1b[0m)\x1b[90m\n    -- JSON-serializable"
        " subtype: typing.Any\x1b[0m\n    \x1b[90m-- Type of type hint:"
        f" <class 'typing.{any_form}'>\x1b[0m\n    - \x1b[94mType hint shown "
        "to the LLM\x1b[0m: 'Any'\n    - \x1b[94mRequired\x1b[0m: False\n  "
        "  - \x1b[94mKind of parameter\x1b[0m: VAR_KEYWORD (4)\n    -"
        " \x1b[94mDefault value\x1b[0m: \x1b[90m<No default value>\x1b[0m\n "
        " - \x1b[92mReturn 0\x1b[0m:\n    - \x1b[94mDescription\x1b[0m: list:"
        " Combined list of all positional inputs\n    -"
        " \x1b[94mType hint\x1b[0m: <class 'list'>\n   "
        " \x1b[90m-- Type of type hint: <class 'type'>\x1b[0m\n    - \x1b[94m"
        "Type hint shown to the LLM\x1b[0m: 'list'\n  - \x1b[92mReturn 1\x1b"
        "[0m:\n    - \x1b[94mDescription\x1b[0m: keywords: Processed keyword "
        "arguments\n    - \x1b[94mType hint\x1b[0m: <class 'dict'>\n    \x1b"
        "[90m-- Type of type hint: <class 'type'>\x1b[0m\n    - \x1b[94mType"
        " hint shown to the LLM\x1b[0m: 'dict'\n"
    )


@pytest.fixture
def function_info_ambiguous_none() -> str:
    return (
        "Function info:\n- \x1b[92mName\x1b[0m: 'ambiguous_none'\n- \x1b"
        "[92mDescription\x1b[0m: 'Process value with fallback options.'"
        "\n  - \x1b[92mParameter value\x1b[0m:\n    - \x1b[94mDescription"
        "\x1b[0m: Input integer or None\n    - \x1b[94mType hint\x1b[0m: "
        "int | None (\x1b[92mJSON OK\x1b[0m)\x1b[90m\n    -- JSON-serializable "
        "subtype: typing.Optional[int]\x1b[0m\n    \x1b[90m-- Type of type hint"
        ": <class 'types.UnionType'>\x1b[0m\n    - \x1b[94mType hint shown to "
        "the LLM\x1b[0m: 'int | None'\n    - \x1b[94mRequired\x1b[0m: True\n  "
        "  - \x1b[94mKind of parameter\x1b[0m: POSITIONAL_OR_KEYWORD (1)\n    "
        "- \x1b[94mDefault value\x1b[0m: \x1b[90m<No default value>\x1b[0m\n "
        " - \x1b[92mParameter fallback\x1b[0m:\n    - \x1b[94mDescription\x1b"
        "[0m: Default value if input is None\n    - \x1b[94mType hint\x1b[0m:"
        " str | list (\x1b[92mJSON OK\x1b[0m)\x1b[90m\n    -- JSON-serializable"
        " subtype: typing.Union[str, list]\x1b[0m\n    \x1b[90m-- Type of type"
        " hint: <class 'types.UnionType'>\x1b[0m\n    - \x1b[94mType hint shown"
        " to the LLM\x1b[0m: 'str | list'\n    - \x1b[94mRequired\x1b[0m: False"
        "\n    - \x1b[94mKind of parameter\x1b[0m: POSITIONAL_OR_KEYWORD (1)\n "
        "   - \x1b[94mDefault value\x1b[0m: []\n  - \x1b[92mParameter check\x1b"
        "[0m:\n    - \x1b[94mDescription\x1b[0m: "
        "Optional validation callback\n    - \x1b[94mType hint\x1b[0m: "
        "collections.abc.Callable[[], bool] | None (\x1b[92mJSON OK\x1b[0m)"
        "\x1b[90m\n    -- JSON-serializable subtype: None\x1b[0m\n   "
        " \x1b[90m-- Type of type hint: <class 'types.UnionType'>\x1b[0m\n"
        "    - \x1b[94mType hint shown to the LLM\x1b[0m: 'Callable[[], bool] |"
        " None'\n    - \x1b[94mRequired\x1b[0m: False\n    "
        "- \x1b[94mKind of parameter\x1b[0m: POSITIONAL_OR_KEYWORD (1)\n "
        " - \x1b[92mReturns\x1b[0m:\n    - \x1b[94mDescription\x1b[0m: "
        "Processed string or None\n    - \x1b[94mType hint\x1b[0m: str | None\n"
        "    \x1b[90m-- Type of type hint: <class 'types.UnionType'>\x1b[0m\n  "
        "  - \x1b[94mType hint shown to the LLM\x1b[0m: 'str | None'\n"
    )


@pytest.fixture
def info_from_ds_empty_fn() -> str:
    return (
        "Function info (inferred from docstring):\n\x1b[90m  - No parameter "
        "information\n\x1b[0m\x1b[90m  - No return information\n\x1b[0m"
    )


@pytest.fixture
def info_from_sig_empty_fn() -> str:
    return (
        "Function info (inferred from signature):\n\x1b[90m  - No parameter"
        " information\n\x1b[0m  - \x1b[92mReturns\x1b[0m:\n    - "
        "\x1b[94mDescription (if in Annotated)\x1b[0m: \x1b[90m<No description>"
        "\x1b[0m\n    - \x1b[94mType hint\x1b[0m: None\n    \x1b[90m-- Type"
        " of type hint: <class 'NoneType'>\x1b[0m\n"
    )


@pytest.fixture
def function_info_empty_fn() -> str:
    return (
        "Function info:\n- \x1b[92mName\x1b[0m: 'empty_fn'\n- \x1b["
        "92mDescription\x1b[0m: 'empty'\n\x1b[90m  - No"
        " parameter information\n\x1b[0m  - \x1b[92mReturns\x1b[0m:\n    - "
        "\x1b[94mDescription\x1b[0m: \x1b[90m<No description>\x1b[0m\n    - "
        "\x1b[94mType hint\x1b[0m: None\n    \x1b[90m-- Type of type hint:"
        " <class 'NoneType'>\x1b[0m\n    - \x1b[94mType hint shown to the LLM"
        "\x1b[0m: 'None'\n"
    )


def remove_ansi(text: str) -> str:
    return re.sub(r"\x1b\[[0-9;]*m", "", text)


def test_print_function_info_from_sig(info_from_sig_simple_func_1: str) -> None:
    assert (
        info_from_signature(signature(simple_func_1)).pretty_print(colors=True)  # pyright: ignore[reportUnknownArgumentType]
        == info_from_sig_simple_func_1
    )
    assert str(info_from_signature(signature(simple_func_1))) == remove_ansi(  # pyright: ignore[reportUnknownArgumentType]
        info_from_sig_simple_func_1
    )


def test_print_function_info_from_ds(info_from_ds_simple_func_1: str) -> None:
    assert (
        info_from_docstring(
            simple_func_1,  # pyright: ignore[reportUnknownArgumentType]
            signature(simple_func_1),  # pyright: ignore[reportUnknownArgumentType]
        ).pretty_print(colors=True)
        == info_from_ds_simple_func_1
    )
    assert str(
        info_from_docstring(
            simple_func_1,  # pyright: ignore[reportUnknownArgumentType]
            signature(simple_func_1),  # pyright: ignore[reportUnknownArgumentType]
        )
    ) == remove_ansi(info_from_ds_simple_func_1)


def test_print_function_info(function_info_simple_func_1: str) -> None:
    assert (
        extract_function_info(simple_func_1).pretty_print(colors=True)  # pyright: ignore[reportUnknownArgumentType]
        == function_info_simple_func_1
    )
    assert str(extract_function_info(simple_func_1)) == remove_ansi(  # pyright: ignore[reportUnknownArgumentType]
        function_info_simple_func_1
    )


def test_print_function_info_one_return(
    function_info_ambiguous_none: str,
) -> None:
    assert (
        extract_function_info(ambiguous_none).pretty_print(colors=True)  # pyright: ignore[reportUnknownArgumentType]
        == function_info_ambiguous_none
    )
    assert str(extract_function_info(ambiguous_none)) == remove_ansi(  # pyright: ignore[reportUnknownArgumentType]
        function_info_ambiguous_none
    )


def test_print_function_info_empty_fn(
    function_info_empty_fn: str,
) -> None:
    assert (
        extract_function_info(empty_fn).pretty_print(colors=True)
        == function_info_empty_fn
    )
    assert str(extract_function_info(empty_fn)) == remove_ansi(
        function_info_empty_fn
    )


def test_print_function_info_from_sig_empty_fn(
    info_from_sig_empty_fn: str,
) -> None:
    assert (
        info_from_signature(signature(empty_fn)).pretty_print(colors=True)
        == info_from_sig_empty_fn
    )
    assert str(info_from_signature(signature(empty_fn))) == remove_ansi(
        info_from_sig_empty_fn
    )


def test_print_function_info_from_ds_empty_fn(
    info_from_ds_empty_fn: str,
) -> None:
    assert (
        info_from_docstring(empty_fn, signature(empty_fn)).pretty_print(
            colors=True
        )
        == info_from_ds_empty_fn
    )
    assert str(
        info_from_docstring(empty_fn, signature(empty_fn))
    ) == remove_ansi(info_from_ds_empty_fn)


def test_add_indentation_with_trailing_newline() -> None:
    text = "Hello\nWorld\n"
    indentation = 4
    expected = "    Hello\n    World\n"
    assert add_indentation(text, indentation) == expected


def test_add_indentation_without_trailing_newline() -> None:
    text = "Hello\nWorld"
    indentation = 8
    expected = "        Hello\n        World"
    assert add_indentation(text, indentation) == expected


def test_add_indentation_empty_string() -> None:
    text = ""
    indentation = 4
    expected = ""
    assert add_indentation(text, indentation) == expected


def test_nested_blocks_with_add_indentation() -> None:
    first_block = "Line 1\nLine 2"
    second_block = "first block:\n" + add_indentation(first_block, 4)
    third_block = "second block:\n" + add_indentation(second_block, 4)

    expected = "second block:\n    first block:\n        Line 1\n        Line 2"

    assert third_block == expected


def test_process_typehint_set_mode_annotated() -> None:
    assert process_typehint(
        Annotated[int, "A string to process."], return_type="set"
    ) == {Annotated, int}


def test_process_typehint_set_mode_annotated_two_annotations() -> None:
    assert process_typehint(
        Annotated[int, "A string to process.", int], return_type="set"
    ) == {Annotated, int}


def test_process_typehint_set_mode_union() -> None:
    assert process_typehint(int | str, return_type="set") == {int, str}


def test_process_typehint_set_mode_generic() -> None:
    assert process_typehint(list[int | dict[str, int]], return_type="set") == {
        list,
        int,
        dict,
        str,
    }


def test_process_typehint_set_mode_literal() -> None:
    assert process_typehint(Literal["foo", "bar"], return_type="set") == {
        Literal,
        "foo",
        "bar",
    }


def test_process_typehint_set_mode_literal_union() -> None:
    assert process_typehint(
        Literal["foo", "bar"] | int | None, return_type="set"
    ) == {Literal, "foo", "bar", int, NoneType}


def test_process_typehint_set_mode_tuple() -> None:
    assert process_typehint(Callable[[int, str], int], return_type="set") == {
        Callable,
        int,
        str,
        int,
    }


print_hello_docstring = """Name: 'print_hello'

Description
-----------
Print hello.

Parameters
----------
user_name : str
    The name of the user to print hello to.

Returns
-------
str
    The string "Hello, {user_name}!"."""

print_hello_docstring_no_name = """Description
-----------
Print hello.

Parameters
----------
user_name : str
    The name of the user to print hello to.

Returns
-------
str
    The string "Hello, {user_name}!"."""


@action
def print_hello(user_name: str) -> str:
    """Print hello.

    Args:
        user_name: The name of the user to print hello to.

    Returns:
        The string "Hello, {user_name}!".
    """
    return f"Hello, {user_name}!"  # pragma: no cover


def test_docstring() -> None:
    assert print_hello.get_docstring(include_name=True) == print_hello_docstring
    assert (
        print_hello.get_docstring(include_name=False)
        == print_hello_docstring_no_name
    )


@action
def print_hello_no_desc() -> str:
    return "Hello, world!"  # pragma: no cover


print_hello_no_desc_docstring = """Name: 'print_hello_no_desc'

Returns
-------
str"""


def test_docstring_no_desc() -> None:
    assert (
        print_hello_no_desc.get_docstring(include_name=True)
        == print_hello_no_desc_docstring
    )


@action
def no_returns() -> None:
    pass  # pragma: no cover


no_returns_docstring = """Returns
-------
None"""


def test_docstring_no_returns() -> None:
    assert no_returns.get_docstring(include_name=False) == no_returns_docstring


@action
def multiple_returns_with_desc() -> tuple[int, str]:
    """Multiple returns.

    Returns:
        (int): The integer 1.
        (str): The string "hello".
    """
    return 1, "hello"  # pragma: no cover


multiple_returns_with_desc_docstring = """Description
-----------
Multiple returns.

Returns
-------
0 : int
    The integer 1.
1 : str
    The string "hello"."""


@action
def multiple_returns_no_desc() -> tuple[int, str]:
    return 1, "hello"  # pragma: no cover


multiple_returns_no_desc_docstring = """Returns
-------
0 : int
1 : str"""


def test_docstring_multiple_returns() -> None:
    assert (
        multiple_returns_with_desc.get_docstring(include_name=False)
        == multiple_returns_with_desc_docstring
    )


def test_docstring_multiple_returns_no_desc() -> None:
    assert (
        multiple_returns_no_desc.get_docstring(include_name=False)
        == multiple_returns_no_desc_docstring
    )


@action
def default_values(a: int = 1, b: str = "hello") -> None:
    _ = a, b  # pragma: no cover


default_values_docstring = """Parameters
----------
a : int
    Default: 1

b : str
    Default: 'hello'

Returns
-------
None"""


def test_default_values() -> None:
    assert (
        default_values.get_docstring(include_name=False)
        == default_values_docstring
    )
