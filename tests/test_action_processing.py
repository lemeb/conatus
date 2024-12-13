"""Tests for the functions that process functions and extract info from them."""
# pyright: reportUnknownVariableType=false, reportUnknownArgumentType=false, reportUnknownParameterType=false

from collections import OrderedDict
from collections.abc import Callable
from inspect import signature
from typing import Any

import pytest

from conatus.actions.utils._types import (
    FunctionInfo,
    FunctionInfoFromDocstring,
    FunctionInfoFromSignature,
)
from conatus.actions.utils.docstring import info_from_docstring
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_models,
    info_from_signature,
    reconcile_info,
)
from tests.fixtures.raw_functions import (
    ActionTest3,
    action3_function_info,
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
    get_default_config,
    higher_order_function,
    process_coordinates,
    process_record,
    process_stream,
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
    validation_get_default_config,
    validation_higher_order_function,
    validation_process_coordinates,
    validation_process_record,
    validation_process_stream,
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
    (complex_annotations, validation_complex_annotations),
    (draw_shapes, validation_draw_shapes),
    (process_stream, validation_process_stream),
    (process_record, validation_process_record),
    (base_transformer, validation_base_transformer),
    (higher_order_function, validation_higher_order_function),
    (process_tree, validation_process_tree),
    (ambiguous_none, validation_ambiguous_none),
    (variadic_generic_function, validation_variadic_generic_function),
    (ActionTest3.add_record_and_return_average, action3_function_info),
    (get_default_config, validation_get_default_config),
    (process_coordinates, validation_process_coordinates),
    (update_user_settings, validation_update_user_settings),
    (create_product, validation_create_product),
]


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
    remove_self = getattr(func, "__is_action_function", False)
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
        "process_stream",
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
                fn_name=func.__name__,
                override_type_hint_for_llm=override_type_hint_for_llm,
            ),
        )
        assert val3 == att3
        _ = generate_pydantic_models(att3, func)
