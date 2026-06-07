"""Tests for the functions that process functions and extract info from them."""

# pyright: reportUnknownVariableType=false, reportUnknownArgumentType=false, reportUnknownParameterType=false, reportPrivateUsage=false
import importlib
import sys
from collections import OrderedDict
from collections.abc import Callable
from inspect import signature
from typing import TYPE_CHECKING, Any, cast

import pytest

from conatus.actions.decorators import action
from conatus.actions.utils.docstring import info_from_docstring
from conatus.actions.utils.function_info_types import (
    FunctionInfo,
    FunctionInfoFromDocstring,
    FunctionInfoFromSignature,
    ParamInfoFromSignature,
    ParamKind,
    ReturnInfoFromSignature,
)
from conatus.actions.utils.schema_extraction import (
    extract_function_info,
    generate_pydantic_models,
    info_from_signature,
    reconcile_info,
)
from conatus_common._types import Existing, FunctionDefinition, ParamType
from conatus_common.errors import PassiveActionCannotReturnError
from tests.fixtures.raw_functions import (
    ActionTest3,
    FunctionWithTupleArg,
    action3_as_cls_method_function_info,
    ambiguous_none,
    analyze_numeric_data,
    base_transformer,
    batch_process,
    calculate_score,
    complex_annotations,
    create_pipeline,
    create_product,
    draw_shapes,
    empty_fn,
    fn_with_enum_arg,
    function_with_datetime_arg,
    function_with_fake_tuple_return,
    function_with_no_tuple_return,
    function_with_not_json_serializable_dict,
    function_with_other_tuple_return,
    function_with_tuple_return,
    get_default_config,
    higher_order_function,
    process_coordinates,
    process_record,
    process_tree,
    process_user_data,
    simple_func_0,
    simple_func_1,
    transform_data,
    transform_data2,
    update_user_settings,
    validation_ambiguous_none,
    validation_analyze_numeric_data,
    validation_base_transformer,
    validation_batch_process,
    validation_calculate_score,
    validation_complex_annotations,
    validation_create_pipeline,
    validation_create_product,
    validation_draw_shapes,
    validation_empty_fn,
    validation_fn_with_enum_arg,
    validation_function_with_datetime_arg,
    validation_function_with_fake_tuple_return,
    validation_function_with_no_tuple_return,
    validation_function_with_not_json_serializable_dict,
    validation_function_with_other_tuple_return,
    validation_function_with_tuple_arg,
    validation_function_with_tuple_return,
    validation_get_default_config,
    validation_higher_order_function,
    validation_process_coordinates,
    validation_process_record,
    validation_process_tree,
    validation_process_user_data,
    validation_simple_func_0,
    validation_simple_func_1,
    validation_transform_data,
    validation_transform_data2,
    validation_update_user_settings,
    validation_variadic_generic_function,
    variadic_generic_function,
)

if TYPE_CHECKING:
    from types import ModuleType

test_cases = [
    (empty_fn, validation_empty_fn),
    (simple_func_0, validation_simple_func_0),
    (simple_func_1, validation_simple_func_1),
    (calculate_score, validation_calculate_score),
    (process_user_data, validation_process_user_data),
    (transform_data, validation_transform_data),
    (transform_data2, validation_transform_data2),
    (analyze_numeric_data, validation_analyze_numeric_data),
    (batch_process, validation_batch_process),
    (create_pipeline, validation_create_pipeline),
    (draw_shapes, validation_draw_shapes),
    (process_record, validation_process_record),
    (base_transformer, validation_base_transformer),
    (higher_order_function, validation_higher_order_function),
    (process_tree, validation_process_tree),
    (ambiguous_none, validation_ambiguous_none),
    (variadic_generic_function, validation_variadic_generic_function),
    (
        ActionTest3.add_record_and_return_average,
        action3_as_cls_method_function_info,
    ),
    (get_default_config, validation_get_default_config),
    (process_coordinates, validation_process_coordinates),
    (update_user_settings, validation_update_user_settings),
    (create_product, validation_create_product),
    (function_with_tuple_return, validation_function_with_tuple_return),
    (
        function_with_other_tuple_return,
        validation_function_with_other_tuple_return,
    ),
    (
        function_with_fake_tuple_return,
        validation_function_with_fake_tuple_return,
    ),
    (
        function_with_no_tuple_return,
        validation_function_with_no_tuple_return,
    ),
    (FunctionWithTupleArg.process_data, validation_function_with_tuple_arg),
    (
        function_with_not_json_serializable_dict,
        validation_function_with_not_json_serializable_dict,
    ),
    (function_with_datetime_arg, validation_function_with_datetime_arg),
    (fn_with_enum_arg, validation_fn_with_enum_arg),
]

# NOTE: We only add this test case if we're running on Python 3.11 or higher
# because the processing of type aliases is different in Python 3.11
# and Python 3.12 (basically, Python 3.11 eagerly unpacks the type aliases
# in inspect.signature, whereas Python 3.12 does not).
if sys.version_info >= (3, 11):  # pragma: no branch
    test_cases.append((complex_annotations, validation_complex_annotations))  # pyright: ignore[reportUnknownMemberType, reportArgumentType]

function_info_sigs = [
    info_from_signature(
        signature(f[0]),  # type: ignore[arg-type]
        remove_self=getattr(f[0], "__is_action_function", False),
    )
    for f in test_cases
]

all_fns = [f[0] for f in test_cases]


@pytest.mark.parametrize("info_sig", function_info_sigs)
def test_info_from_signature(info_sig: FunctionInfoFromSignature) -> None:
    """Test that the FunctionInfoFromSignature parameters are correctly formed.

    We check for the following:
    - The parameters are in the correct order. (meaning that the `ParamKind` of
      the parameter is greater than or equal to the kind of the previous
      parameter)
    - The parameters are required or optional correctly. (meaning that the
      is_required attribute is True for required parameters and False for
      optional parameters, and that when we start processing optional
      arguments for a `ParamKind`, no required arguments should be encountered.

    Args:
        info_sig: the function info gathered from the signature of the function.

    Raises:
        AssertionError: If the parameters are not in the correct order or if
            required parameters are encountered after optional parameters.
    """
    current_kind = ParamKind.POSITIONAL_ONLY  # equal to 0
    is_required_for_category = True
    for k, v in info_sig.parameters.items():
        match int(v.kind - current_kind):
            case 0:
                pass
            case 1 | 2 | 3 | 4 | 5:  # Right order
                current_kind = v.kind
                is_required_for_category = True
            case _:
                msg = (
                    f"We expect a parameter of kind {current_kind} or higher"
                    f" but got {v.kind} for parameter {k}, meaning the order"
                    f" of parameters is incorrect"
                )
                raise AssertionError(msg)
        match v.is_required:
            case True:
                assert is_required_for_category, (
                    f"Parameter {k} is required for category {current_kind} "
                    f"but it seems that we've already processed optional "
                    f"parameters, meaning the order of parameters is incorrect."
                )
            # Comprehensive pattern matching
            case False:  # pragma: no branch
                is_required_for_category = False


deficient_info_from_signature_wrong_order = FunctionInfoFromSignature(
    parameters=OrderedDict(
        extra=ParamInfoFromSignature(
            kind=ParamKind.VAR_KEYWORD,
            raw_type_hint=Any,
            description=None,
            default_value=...,
            is_required=False,
            is_json_serializable=True,
            json_serializable_subtype=Any,
        ),
        required_pos=ParamInfoFromSignature(
            kind=ParamKind.POSITIONAL_ONLY,
            raw_type_hint=Any,
            description=None,
            default_value=...,
            is_required=True,
            is_json_serializable=True,
            json_serializable_subtype=Any,
        ),
    ),
    returns=ReturnInfoFromSignature(
        raw_type_hint=tuple[list, dict],  # type: ignore[type-arg] # pyright: ignore[reportMissingTypeArgument]
        description=None,
    ),
)

deficient_info_from_signature_missing_required_pos = FunctionInfoFromSignature(
    parameters=OrderedDict(
        numbers=ParamInfoFromSignature(
            kind=ParamKind.VAR_POSITIONAL,
            raw_type_hint=Any,
            description=None,
            default_value=...,
            is_required=False,
            is_json_serializable=True,
            json_serializable_subtype=Any,
        ),
        numbers2=ParamInfoFromSignature(
            kind=ParamKind.VAR_POSITIONAL,
            raw_type_hint=Any,
            description=None,
            default_value=...,
            is_required=True,
            is_json_serializable=True,
            json_serializable_subtype=Any,
        ),
    ),
    returns=ReturnInfoFromSignature(
        raw_type_hint=None,
        description=None,
    ),
)


def test_deficient_info_from_signature() -> None:
    """Test that the info_from_signature function is correctly formed."""
    with pytest.raises(AssertionError, match="We expect a parameter of kind"):
        test_info_from_signature(deficient_info_from_signature_wrong_order)


def test_deficient_info_from_signature_missing_required_pos() -> None:
    """Test that the info_from_signature function is correctly formed."""
    with pytest.raises(
        AssertionError, match="Parameter numbers2 is required for category"
    ):
        test_info_from_signature(
            deficient_info_from_signature_missing_required_pos
        )


@pytest.mark.filterwarnings("ignore:annotation 'debug_mode' is marked as final")
@pytest.mark.filterwarnings("ignore:typing.NotRequired is not a Python type")
@pytest.mark.parametrize(
    ("func", "validation_dict"),
    test_cases,
    ids=[f[0].__name__ for f in test_cases],
)
def test_function_validation(
    func: Callable[..., Any],  # pyright: ignore[reportExplicitAny]
    validation_dict: OrderedDict[
        str,
        FunctionInfoFromSignature | FunctionInfoFromDocstring | FunctionInfo,
    ],
) -> None:
    remove_self = bool(getattr(func, "__is_action_function", False))
    val0, att0 = (
        validation_dict["function_info_from_sig"],
        info_from_signature(signature(func), remove_self=remove_self),
    )
    assert val0 == att0

    val1, att1 = (
        validation_dict["function_info_from_ds"],
        info_from_docstring(func, signature(func)),
    )
    assert val1 == att1

    override_type_hint_for_llm = False
    if func.__name__ in {
        "complex_annotations",
        "process_tree",
    }:
        override_type_hint_for_llm = True
    if "function_info" in validation_dict:
        val3, att3 = (
            validation_dict["function_info"],
            reconcile_info(
                att0,
                att1,
                desc=None,
                func=func,
                override_type_hint_for_llm=override_type_hint_for_llm,
            ),
        )
        assert val3 == att3
        _ = generate_pydantic_models(att3, use_test_variables_if_none=True)


# NOTE: Didn't figure out a way to properly filter warnings (probably a pytest
# quirk), so we're just skipping these functions.
functions_with_superfluous_warnings = [
    variadic_generic_function,
    process_record,
]


@pytest.mark.filterwarnings("ignore:annotation 'debug_mode' is marked as final")
@pytest.mark.parametrize("func", all_fns)
def test_make_action_from_func(func: Callable[..., ParamType]) -> None:
    """Test that the make_action_from_func function works for all functions."""
    if func not in functions_with_superfluous_warnings:
        a = action(func)
        assert a.retrievability_info.origin_type == "decorator"
        assert a.retrievability_info.origin_module == func.__module__
        assert a.retrievability_info.origin_qualname == func.__qualname__
        assert a.retrievability_info.recipe_retrievable is True
        module = importlib.import_module(a.retrievability_info.origin_module)
        if "." in a.retrievability_info.origin_qualname:
            qual_names = a.retrievability_info.origin_qualname.split(".")
            for q in qual_names[:-1]:
                module = cast("ModuleType", getattr(module, q))
            name = qual_names[-1]
        else:
            name = a.retrievability_info.origin_qualname
        assert getattr(module, name) == func


def fn_with_existing(existing_var: Existing[int]) -> int:
    """Test function.

    Args:
        existing_var: The existing variable to use.

    Returns:
        int: The existing variable multiplied by 10.
    """
    return existing_var * 10


def fn_with_optional_existing(existing_var: Existing[int] = 2) -> int:
    """Test function.

    Args:
        existing_var: The existing variable to use.

    Returns:
        int: The existing variable multiplied by 10.
    """
    return existing_var * 10


def fn_without_existing(non_existing_var: int) -> int:
    """Test function.

    Args:
        non_existing_var: The non-existing variable to use.

    Returns:
        The non-existing variable multiplied by 10.
    """
    return non_existing_var * 10


def fn_with_default_value(existing_var: int = 2) -> int:
    """Test function.

    Args:
        existing_var: The existing variable to use.

    Returns:
        int: The existing variable multiplied by 10.
    """
    return existing_var * 10


def fn_with_optional_existing_or_int(
    existing_var: Existing[int] | int = 2,
) -> int:
    """Test function.

    Args:
        existing_var: The existing variable to use.

    Returns:
        int: The existing variable multiplied by 10.
    """
    return existing_var * 10


def test_existing_makes_non_json_serializable() -> None:
    """Test that Existing makes a function non-json serializable."""
    a = action(fn_with_existing)
    assert a.always_available is False
    assert a.discriminator_keys == ["fn_with_existing$existing_var"]
    val = 30
    assert a(val) == val * 10
    osc: FunctionDefinition = a.get_openai_schema(strict_mode=True)
    val = 30
    assert a(val) == val * 10
    properties = osc["parameters"]["properties"]
    assert isinstance(properties, dict)
    assert cast("dict[str, ParamType]", properties).get("existing_var") == {
        "$ref": "#/$defs/existing_var_possible_variables",
    }


def test_optional_existing_makes_json_serializable() -> None:
    """Test that Existing makes a function non-json serializable."""
    a = action(fn_with_optional_existing)
    assert a.always_available is True
    assert a.discriminator_keys == []
    osc: FunctionDefinition = a.get_openai_schema(strict_mode=True)
    val = 30
    assert a(val) == val * 10
    assert a() == 2 * 10
    properties = osc["parameters"]["properties"]
    assert isinstance(properties, dict)
    assert cast("dict[str, ParamType]", properties).get("existing_var") == {
        "anyOf": [
            {"$ref": "#/$defs/existing_var_possible_variables"},
            {"type": "null"},
        ]
    }


def test_no_existing_makes_json_serializable() -> None:
    """Test that Existing makes a function non-json serializable."""
    a = action(fn_without_existing)
    assert a.always_available is True
    assert a.discriminator_keys == []
    osc = a.get_openai_schema(strict_mode=True)
    val = 30
    assert a(val) == val * 10
    properties = osc["parameters"]["properties"]
    assert isinstance(properties, dict)
    assert cast("dict[str, ParamType]", properties).get("non_existing_var") == {
        "anyOf": [
            {"type": "number"},
            {"$ref": "#/$defs/non_existing_var_possible_variables"},
        ],
        "description": ("(type: int) The non-existing variable to use."),
        "title": "Non Existing Var",
    }


def test_default_value_makes_json_serializable() -> None:
    """Test that a default value makes a function json serializable."""
    a = action(fn_with_default_value)
    assert a.always_available is True
    assert a.discriminator_keys == []
    osc: FunctionDefinition = a.get_openai_schema(strict_mode=True)
    val = 30
    assert a(val) == val * 10
    assert a() == 2 * 10
    properties = osc["parameters"]["properties"]
    assert isinstance(properties, dict)
    assert cast("dict[str, ParamType]", properties).get("existing_var") == {
        "anyOf": [
            {"type": "number"},
            {"$ref": "#/$defs/existing_var_possible_variables"},
            {"type": "null"},
        ],
        "description": (
            "(type: int) The existing variable to use. -- Default: 2"
        ),
        "title": "Existing Var",
    }


def test_optional_existing_or_int_makes_json_serializable() -> None:
    """Test that an optional existing or int makes json serializable."""
    a = action(fn_with_optional_existing_or_int)
    assert a.always_available is True
    assert a.discriminator_keys == []
    osc: FunctionDefinition = a.get_openai_schema(strict_mode=True)
    val = 30
    assert a(val) == val * 10
    assert a() == 2 * 10
    properties = osc["parameters"]["properties"]
    assert isinstance(properties, dict)
    assert cast("dict[str, ParamType]", properties).get("existing_var") == {
        "anyOf": [
            {"type": "number"},
            {"$ref": "#/$defs/existing_var_possible_variables"},
            {"type": "null"},
        ],
        "description": (
            "(type: int (only existing variables) | int) "
            "The existing variable to use. -- Default: 2"
        ),
        "title": "Existing Var",
    }


def test_passive_action_return_validation() -> None:
    """Test that passive actions can only return None or Any."""

    def passive_action_with_return() -> int:
        """A passive action that returns an int.

        Returns:
            int: The return value.
        """
        return 42  # pragma: no cover

    def passive_action_with_none_return() -> None:
        """A passive action that returns None."""
        return  # pragma: no cover

    def passive_action_with_any_return() -> Any:  # noqa: ANN401 # pyright: ignore[reportExplicitAny, reportAny]
        """A passive action that returns Any.

        Returns:
            Any: The return value.
        """
        return None  # pragma: no cover

    # Test that a passive action with a non-None/Any return type raises an error
    with pytest.raises(PassiveActionCannotReturnError):
        _ = extract_function_info(
            passive_action_with_return,
            is_action_function=False,
            passive=True,
        )

    # Test that passive actions with None or Any return types work fine
    _ = extract_function_info(
        passive_action_with_none_return,
        is_action_function=False,
        passive=True,
    )
    _ = extract_function_info(
        passive_action_with_any_return,
        is_action_function=False,
        passive=True,
    )
