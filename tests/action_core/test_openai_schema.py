"""Testing the conversion of JSONSchema to OpenAI's schema."""

from collections.abc import Callable

import pytest

from conatus.actions.action import action
from conatus.actions.exceptions import OpenAIStrictCastError
from conatus.actions.json_schema import generate_openai_json_schema
from tests.fixtures.raw_functions import (
    all_functions,  # pyright: ignore[reportUnknownVariableType]
    process_record,
    variadic_generic_function,
)

non_strict_functions = [
    "calculate_score",
    "process_user_data",
    "batch_process",
    "complex_annotations",
    "higher_order_function",
    "ambiguous_none",
    "update_user_settings",
    "write_nested_untyped_product_to_db",
    "draw_shapes",
    "function_with_generic_dict",
    "simple_untyped_func",
]

all_functions_copy = all_functions.copy()  # pyright: ignore[reportUnknownVariableType]
# Remove the functions that raise superfluous warnings
all_functions_copy.remove(variadic_generic_function)  # pyright: ignore[reportUnknownMemberType]
all_functions_copy.remove(process_record)  # pyright: ignore[reportUnknownMemberType]


@pytest.mark.parametrize("fn", all_functions_copy)  # pyright: ignore[reportUnknownArgumentType]
def test_openai_schema_strict(fn: Callable[..., object | None]) -> None:
    """Test the conversion of JSONSchema to OpenAI's schema. (strict)"""
    a = action(fn)
    if fn.__name__ in non_strict_functions:
        assert a.strict_mode is False
        with pytest.raises(
            OpenAIStrictCastError, match="Incorrect schema for strict mode"
        ):
            tool_res = generate_openai_json_schema(
                a._pydantic_models.json_schema,  # pyright: ignore[reportPrivateUsage]
                strict_mode=True,
            )
    else:
        assert a.strict_mode is True
        tool_res = generate_openai_json_schema(
            a._pydantic_models.json_schema,  # pyright: ignore[reportPrivateUsage]
            strict_mode=True,
        )
        assert type(tool_res) is dict


@pytest.mark.parametrize("fn", all_functions_copy)  # pyright: ignore[reportUnknownArgumentType]
def test_openai_schema_non_strict(fn: Callable[..., object | None]) -> None:
    """Test the conversion of JSONSchema to OpenAI's schema. (non-strict)"""
    a = action(fn)
    tool_res = generate_openai_json_schema(
        a._pydantic_models.json_schema,  # pyright: ignore[reportPrivateUsage]
        strict_mode=False,
    )
    assert type(tool_res) is dict


@pytest.mark.parametrize("fn", all_functions_copy)  # pyright: ignore[reportUnknownArgumentType]
def test_openai_schema_thru_property(fn: Callable[..., object | None]) -> None:
    """Test the conversion of JSONSchema to OpenAI's schema. (thru property)"""
    a = action(fn)
    tool_res = a.openai_schema
    assert type(tool_res) is dict
