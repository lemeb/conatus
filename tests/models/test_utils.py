"""Tests for utility functions."""

# Fine to import from conatus.models._utils here, because this file is part of
# the conatus.models module.
# pyright: reportPrivateUsage=false
# ruff: noqa: PLC2701

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Any

from pydantic import BaseModel

from conatus.models._utils import recursive_dict
from conatus.models.config import ModelConfig

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections.abc import Mapping

################################################################################
# FIXTURES
################################################################################


class SimpleModel(BaseModel):
    """A simple Pydantic model for testing."""

    name: str
    age: int


class NestedModel(BaseModel):
    """A Pydantic model with nested models."""

    simple: SimpleModel
    description: str


class ListModel(BaseModel):
    """A Pydantic model with lists of models."""

    items: list[SimpleModel]
    count: int


class RecursiveModel(BaseModel):
    """A Pydantic model with recursive references."""

    name: str
    parent: RecursiveModel | None = None


DEFAULT_VALUE = 42


class MyTestConfig(ModelConfig):
    """A test configuration model."""

    name: str = "default"
    value: int = DEFAULT_VALUE

    def __init__(
        self, name: str | None = None, value: int | None = None
    ) -> None:
        """Initialize the model."""
        self.name = name or "default"
        self.value = value or DEFAULT_VALUE
        super().__init__()

    @classmethod
    @override
    def from_dict(cls, data: Mapping[str, Any]) -> MyTestConfig:  # pyright: ignore[reportExplicitAny, reportIncompatibleMethodOverride]
        """Create a new instance from a dictionary.

        Args:
            data: The dictionary to create the new instance from.

        Returns:
            A new instance of the model.
        """
        return cls(**data)  # pyright: ignore[reportAny]

    @classmethod
    @override
    def from_dict_instance_or_none(  # pyright: ignore[reportIncompatibleMethodOverride]
        cls,
        config: MyTestConfig | Mapping[str, Any] | None,  # pyright: ignore[reportExplicitAny]
    ) -> MyTestConfig:
        """Create a new instance from a dictionary or an instance.

        Args:
            config: The dictionary or instance to create the new instance from.

        Returns:
            A new instance of the model.
        """
        return super().from_dict_instance_or_none(config)  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]


################################################################################
# RECURSIVE_DICT
################################################################################


def test_recursive_dict_simple_model() -> None:
    """Test recursive_dict with a simple model."""

    model = SimpleModel(name="John", age=30)
    result = recursive_dict(model)
    assert result == {"name": "John", "age": 30}


def test_recursive_dict_nested_model() -> None:
    """Test recursive_dict with nested models."""

    simple = SimpleModel(name="John", age=30)
    nested = NestedModel(simple=simple, description="Test")
    result = recursive_dict(nested)
    assert result == {
        "simple": {"name": "John", "age": 30},
        "description": "Test",
    }


def test_recursive_dict_list_model() -> None:
    """Test recursive_dict with models containing lists."""

    items = [
        SimpleModel(name="John", age=30),
        SimpleModel(name="Jane", age=25),
    ]
    model = ListModel(items=items, count=2)
    result = recursive_dict(model)
    assert result == {
        "items": [
            {"name": "John", "age": 30},
            {"name": "Jane", "age": 25},
        ],
        "count": 2,
    }


def test_recursive_dict_recursive_model() -> None:
    """Test recursive_dict with recursive model references."""

    parent = RecursiveModel(name="Parent")
    child = RecursiveModel(name="Child", parent=parent)
    result = recursive_dict(child)
    assert result == {
        "name": "Child",
        "parent": {
            "name": "Parent",
            "parent": None,
        },
    }


def test_recursive_dict_non_model_values() -> None:
    """Test recursive_dict with non-model values."""

    class MixedModel(BaseModel):
        """A model with mixed value types."""

        name: str
        numbers: list[int]
        flag: bool
        nested: dict[str, Any]  # pyright: ignore[reportExplicitAny]

    model = MixedModel(
        name="Test",
        numbers=[1, 2, 3],
        flag=True,
        nested={"key": "value", "number": 42},
    )
    result = recursive_dict(model)
    assert result == {
        "name": "Test",
        "numbers": [1, 2, 3],
        "flag": True,
        "nested": {"key": "value", "number": 42},
    }


################################################################################
# FROM_DICT_INSTANCE_OR_NONE
################################################################################


def test_from_dict_instance_or_none_none() -> None:
    """Test from_dict_instance_or_none with None input."""
    result = MyTestConfig.from_dict_instance_or_none(None)
    assert isinstance(result, MyTestConfig)
    assert result.name == "default"
    assert result.value == DEFAULT_VALUE


def test_from_dict_instance_or_none_dict() -> None:
    """Test from_dict_instance_or_none with dictionary input."""
    value = 100
    config_dict = {"name": "custom", "value": value}
    result = MyTestConfig.from_dict_instance_or_none(config_dict)
    assert isinstance(result, MyTestConfig)
    assert result.name == "custom"
    assert result.value == value


def test_from_dict_instance_or_none_instance() -> None:
    """Test from_dict_instance_or_none with instance input."""
    value = 200
    config = MyTestConfig(name="existing", value=value)
    result = MyTestConfig.from_dict_instance_or_none(config)
    assert result is config
    assert result.name == "existing"
    assert result.value == value


def test_from_dict_instance_or_none_partial_dict() -> None:
    """Test from_dict_instance_or_none with partial dictionary input."""
    config_dict = {"name": "partial"}
    result = MyTestConfig.from_dict_instance_or_none(config_dict)
    assert isinstance(result, MyTestConfig)
    assert result.name == "partial"
    assert result.value == DEFAULT_VALUE
