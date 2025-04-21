"""Testing the conversion of JSONSchema to OpenAI's schema."""

import sys
from collections.abc import Callable
from typing import Any

import pytest
from pydantic import TypeAdapter

from conatus.actions.action import Action
from conatus.actions.decorators import action
from conatus.actions.exceptions import (
    JSONSchemaIncorrectRefsError,
    OpenAIStrictCastError,
)
from conatus.actions.json_schema import (
    PydanticJSONSchema,
    generate_openai_json_schema,
    get_complete_json_schema,
)
from conatus.actions.preloaded.browsing import add_nodes_to_set, browser_scroll
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from tests.fixtures.json_schema import (
    add_nodes_to_set_json_schema_with_refs,
    add_nodes_to_set_json_schema_without_refs,
    browser_scroll_json_schema_with_refs,
    browser_scroll_json_schema_without_refs,
    mock_fn_json_schema_with_refs,
    mock_fn_json_schema_without_refs,
)
from tests.fixtures.raw_functions import (
    all_functions,  # pyright: ignore[reportUnknownVariableType]
    process_record,
    variadic_generic_function,
)

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (
        TypedDict,  # pyright: ignore[reportUnreachable]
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
    "function_with_generic_dict",
    "simple_untyped_func",
    "draw_shapes",
]


all_functions_copy = all_functions.copy()  # pyright: ignore[reportUnknownVariableType]
all_functions_copy = all_functions.copy()  # pyright: ignore[reportUnknownVariableType]
# Remove the functions that raise superfluous warnings
all_functions_copy.remove(variadic_generic_function)  # pyright: ignore[reportUnknownMemberType]
all_functions_copy.remove(process_record)  # pyright: ignore[reportUnknownMemberType]


@pytest.mark.parametrize("fn", all_functions_copy)  # pyright: ignore[reportUnknownArgumentType]
@pytest.mark.filterwarnings("ignore:annotation 'debug_mode'")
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


def simple_any_fn(x: Any) -> Any:  # pyright: ignore[reportAny, reportExplicitAny] # noqa: ANN401
    """Simple any function.

    Args:
        x: Any object.

    Returns:
        The same object.
    """
    return x  # pyright: ignore[reportAny]


def test_simple_any_fn() -> None:
    a = action(simple_any_fn)
    assert simple_any_fn(a) == a


def test_openai_schema_strict_for_fn_with_no_defs() -> None:
    a = action(simple_any_fn)
    model = generate_pydantic_json_schema_model(
        a._function_info,  # pyright: ignore[reportPrivateUsage]
        compatible_variables={},
        all_variables=[],
    )
    assert a.strict_mode is False
    with pytest.raises(
        OpenAIStrictCastError, match="Incorrect schema for strict mode"
    ):
        _ = generate_openai_json_schema(
            model,
            strict_mode=True,
        )


@pytest.mark.parametrize("fn", all_functions_copy)  # pyright: ignore[reportUnknownArgumentType]
@pytest.mark.filterwarnings("ignore:annotation 'debug_mode'")
def test_openai_schema_non_strict(fn: Callable[..., object | None]) -> None:
    """Test the conversion of JSONSchema to OpenAI's schema. (non-strict)"""
    a = action(fn)
    tool_res = generate_openai_json_schema(
        a._pydantic_models.json_schema,  # pyright: ignore[reportPrivateUsage]
        strict_mode=False,
    )
    assert type(tool_res) is dict


@pytest.mark.parametrize("fn", all_functions_copy)  # pyright: ignore[reportUnknownArgumentType]
@pytest.mark.filterwarnings("ignore:annotation 'debug_mode'")
def test_openai_schema_thru_property(fn: Callable[..., object | None]) -> None:
    """Test the conversion of JSONSchema to OpenAI's schema. (thru property)"""
    a = action(fn)
    tool_res = a.openai_schema
    assert type(tool_res) is dict


def test_openai_schema_fails_with_simple_func_and_no_vars() -> None:
    class ActionWithGenericList(Action):
        """Action with generic list."""

        @Action.function
        def action_with_generic_list(self, x: list) -> list[int]:  # type: ignore[type-arg] # pyright: ignore[reportMissingTypeArgument, reportUnknownParameterType] # pragma: no cover
            """Action with generic list.

            Args:
                x: A list of integers, or maybe not.

            Returns:
                A different list
            """
            _ = x, self  # pyright: ignore[reportUnknownVariableType]
            return [1, 2]

    assert ActionWithGenericList.strict_mode is False

    new_model = generate_pydantic_json_schema_model(
        ActionWithGenericList._function_info,  # pyright: ignore[reportPrivateUsage]
        compatible_variables={},
    )
    with pytest.raises(
        OpenAIStrictCastError, match="Incorrect schema for strict mode"
    ):
        _ = generate_openai_json_schema(
            new_model,
            strict_mode=True,
        )


def test_json_schema_validation_of_list_data_structure() -> None:
    class CoffeeShopMenuItem(TypedDict):
        name: str
        price: float

    cs_ta = TypeAdapter(list[CoffeeShopMenuItem])

    assert cs_ta.json_schema() == {
        "$defs": {
            "CoffeeShopMenuItem": {
                "properties": {
                    "name": {"title": "Name", "type": "string"},
                    "price": {"title": "Price", "type": "number"},
                },
                "required": ["name", "price"],
                "title": "CoffeeShopMenuItem",
                "type": "object",
            }
        },
        "items": {"$ref": "#/$defs/CoffeeShopMenuItem"},
        "type": "array",
    }


def test_openai_schema_with_refs() -> None:
    tool_res = generate_openai_json_schema(
        browser_scroll.pydantic_models.json_schema,
        strict_mode=True,
    )
    assert tool_res == browser_scroll_json_schema_with_refs


def test_openai_schema_without_refs() -> None:
    tool_res = generate_openai_json_schema(
        browser_scroll.pydantic_models.json_schema,
        strict_mode=True,
        remove_refs=True,
    )
    assert tool_res == browser_scroll_json_schema_without_refs


def test_openai_schema_with_refs_add_nodes_to_set() -> None:
    tool_res = generate_openai_json_schema(
        add_nodes_to_set.pydantic_models.json_schema,
        strict_mode=True,
    )
    assert tool_res == add_nodes_to_set_json_schema_with_refs


def test_openai_schema_without_refs_add_nodes_to_set() -> None:
    tool_res = generate_openai_json_schema(
        add_nodes_to_set.pydantic_models.json_schema,
        strict_mode=False,
        remove_refs=True,
    )
    assert tool_res == add_nodes_to_set_json_schema_without_refs


@pytest.fixture
def mock_fn() -> Callable:  # type: ignore[type-arg]  # pyright: ignore[reportMissingTypeArgument, reportUnknownParameterType]
    """Mock function.

    Returns:
        A mock function.
    """

    class TestTypedDict(TypedDict):
        x: list[int]
        y: Any  # pyright: ignore[reportExplicitAny]

    def mock_fn(x: TestTypedDict) -> None:
        _ = x  # pragma: no cover

    return mock_fn


def test_openai_schema_with_dataclass(mock_fn: Callable) -> None:  # type: ignore[type-arg]  # pyright: ignore[reportUnknownParameterType, reportMissingTypeArgument]
    a = action(mock_fn)  # pyright: ignore[reportUnknownArgumentType, reportUnknownVariableType]
    tool_res = generate_openai_json_schema(
        a.pydantic_models.json_schema,
        strict_mode=False,
    )
    assert tool_res == mock_fn_json_schema_with_refs


def test_openai_schema_without_refs_mock_fn(mock_fn: Callable) -> None:  # type: ignore[type-arg]  # pyright: ignore[reportUnknownParameterType, reportMissingTypeArgument]
    a = action(mock_fn)  # pyright: ignore[reportUnknownArgumentType, reportUnknownVariableType]
    tool_res = generate_openai_json_schema(
        a.pydantic_models.json_schema,
        strict_mode=False,
        remove_refs=True,
    )
    assert tool_res == mock_fn_json_schema_without_refs


def test_attempt_remove_refs() -> None:
    class TeaHouseMenuItem(TypedDict):
        name: str
        price: float

    schema, _ = get_complete_json_schema(
        TypeAdapter(list[TeaHouseMenuItem]),
        convert_non_objects_to_objects=True,
    )
    assert "$defs" in schema
    schema["properties"]["item"]["items"]["$ref"] = "#/$defs/NonExistentDef"
    pyd_jsc = PydanticJSONSchema(**schema)  # pyright: ignore[reportAny]
    with pytest.raises(
        JSONSchemaIncorrectRefsError,
        match=(
            r"Reference \#/\$defs/NonExistentDef not found in definitions: "
            r"\[TeaHouseMenuItem\]"
        ),
    ):
        pyd_jsc.remove_refs()


###############################################################################
# TESTS CONVERSIONS OF TYPE ADAPTERS TO PROPER JSON SCHEMAS
###############################################################################


def test_openai_schema_with_type_adapter() -> None:
    schema, _ = get_complete_json_schema(
        TypeAdapter(dict[str, Any]),  # pyright: ignore[reportExplicitAny]
        convert_non_objects_to_objects=True,
    )
    assert schema == {
        "properties": {
            "item": {"additionalProperties": True, "type": "object"}
        },
        "title": "itemJSONSchema",
        "type": "object",
    }


def test_openai_schema_with_type_adapter_with_additional_properties_false() -> (
    None
):
    schema, _ = get_complete_json_schema(
        TypeAdapter(tuple[int, int]),
        convert_non_objects_to_objects=True,
    )
    assert schema == {
        "type": "object",
        "title": "itemJSONSchema",
        "properties": {
            "item": {
                "maxItems": 2,
                "minItems": 2,
                "prefixItems": [{"type": "integer"}, {"type": "integer"}],
                "type": "array",
            }
        },
    }
    pyd_jsc = PydanticJSONSchema(**schema)  # pyright: ignore[reportAny]
    pyd_jsc.remove_refs()
    assert pyd_jsc.model_dump() == {
        "properties": {
            "item": {
                "title": None,
                "description": None,
                "items": {"title": None, "description": None},
                "max_items": 2,
                "min_items": 2,
                "prefix_items": [
                    {
                        "title": None,
                        "description": None,
                        "enum": None,
                        "default": None,
                        "type_": "integer",
                        "exclusive_maximum": None,
                        "exclusive_minimum": None,
                        "maximum": None,
                        "minimum": None,
                    },
                    {
                        "title": None,
                        "description": None,
                        "enum": None,
                        "default": None,
                        "type_": "integer",
                        "exclusive_maximum": None,
                        "exclusive_minimum": None,
                        "maximum": None,
                        "minimum": None,
                    },
                ],
                "default": None,
                "unique_items": None,
                "type_": "array",
            }
        },
        "required": None,
        "title": "itemJSONSchema",
        "description": None,
        "type_": "object",
        "defs": None,
    }
