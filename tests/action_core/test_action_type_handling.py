"""Test the type handling of actions."""

import sys

import pandas as pd

from conatus.actions.utils.type_hint_handling import is_json_serializable_type

if sys.version_info >= (3, 12):
    from typing import TypeAliasType
else:  # pragma: no cover
    from typing_extensions import (
        TypeAliasType,  # pyright: ignore[reportUnreachable]
    )


def test_typealiastype_is_properly_handled() -> None:
    """Test that TypeAliasType is properly handled."""
    complex_json_serializable_type = TypeAliasType(  # pyright: ignore[reportGeneralTypeIssues]
        "complex_json_serializable_type", (int | str)
    )
    assert is_json_serializable_type(complex_json_serializable_type) == (
        True,
        int | str,
    )

    complex_partially_json_serializable_type = TypeAliasType(  # pyright: ignore[reportGeneralTypeIssues]
        "complex_partially_json_serializable_type", (int | str | pd.DataFrame)
    )
    assert is_json_serializable_type(
        complex_partially_json_serializable_type
    ) == (
        True,
        int | str,
    )

    complex_non_json_serializable_type = TypeAliasType(  # pyright: ignore[reportGeneralTypeIssues]
        "complex_non_json_serializable_type",
        (pd.Series | pd.DataFrame),  # type: ignore[type-arg] # pyright: ignore[reportMissingTypeArgument]
    )
    assert is_json_serializable_type(complex_non_json_serializable_type) == (
        False,
        ...,
    )
