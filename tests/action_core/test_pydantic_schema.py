"""Testing the pydantic JSON schema creation."""

import pytest

from conatus.actions.decorators import action
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from conatus_common.errors import (
    NoCompatibleVariablesFoundForNonJSONSerializableError,
)
from tests.fixtures.raw_functions import simple_func_0, transform_data


def test_correct_pydantic_schema_creation() -> None:
    """Testing the pydantic JSON schema creation."""
    function_info = action(simple_func_0)._function_info  # pyright: ignore[reportPrivateUsage]
    _ = generate_pydantic_json_schema_model(
        function_info, compatible_variables=None
    )


def test_incorrect_pydantic_schema_creation() -> None:
    """Testing the pydantic JSON schema creation."""
    function_info = action(transform_data)._function_info  # pyright: ignore[reportPrivateUsage]
    with pytest.raises(NoCompatibleVariablesFoundForNonJSONSerializableError):
        _ = generate_pydantic_json_schema_model(
            function_info, compatible_variables={}
        )


def test_incorrect_pydantic_schema_creation_with_none() -> None:
    """Testing the pydantic JSON schema creation."""
    function_info = action(transform_data)._function_info  # pyright: ignore[reportPrivateUsage]
    with pytest.raises(NoCompatibleVariablesFoundForNonJSONSerializableError):
        _ = generate_pydantic_json_schema_model(
            function_info, compatible_variables=None
        )


def test_pydantic_schema_creation_with_test_variables() -> None:
    """Testing the pydantic JSON schema creation."""
    function_info = action(transform_data)._function_info  # pyright: ignore[reportPrivateUsage]
    _ = generate_pydantic_json_schema_model(
        function_info,
        use_test_variables_if_none=True,
    )
