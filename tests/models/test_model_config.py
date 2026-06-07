"""Tests for the ModelConfig class."""

# Fine to use conatus_common._types
# pyright: reportPrivateUsage=false
# ruff: noqa: PLC2701
from __future__ import annotations

import secrets
import sys

import pytest

from conatus.models.config import ModelConfig, ModelConfigTD
from conatus_common._types import CTUS_NOT_GIVEN

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )


@pytest.fixture
def max_tokens() -> int:
    return 1000 + secrets.randbelow(1000)


@pytest.fixture
def temperature() -> float:
    return 0.7 + (secrets.randbelow(300) / 1000)


def test_basic_configuration(max_tokens: int, temperature: float) -> None:
    """Test basic configuration creation and properties."""
    config = ModelConfig(
        api_key="test_key",
        model_name="test_model",
        max_tokens=max_tokens,
        temperature=temperature,
    )

    assert config.api_key == "test_key"
    assert config.model_name == "test_model"
    assert config.max_tokens == max_tokens
    assert config.temperature == temperature
    assert config.not_given_sentinel is CTUS_NOT_GIVEN


def test_to_kwargs_without_specification(max_tokens: int) -> None:
    """Test to_kwargs without a specification."""
    config = ModelConfig(
        api_key="test_key",
        model_name="test_model",
        max_tokens=max_tokens,
    )

    kwargs = config.to_kwargs()
    assert isinstance(kwargs, dict)
    assert kwargs.get("api_key") == "test_key"
    assert kwargs.get("model_name") == "test_model"
    assert kwargs.get("max_tokens") == max_tokens
    assert "not_given_sentinel" not in kwargs


def test_to_kwargs_with_specification(
    max_tokens: int, temperature: float
) -> None:
    """Test to_kwargs with a specification."""

    class TestSpec(TypedDict, total=False):
        api_key: str
        model_name: str
        max_tokens: int

    config = ModelConfig(
        api_key="test_key",
        model_name="test_model",
        max_tokens=max_tokens,
        temperature=temperature,  # Not in spec
    )

    kwargs = config.to_kwargs(specification=TestSpec)
    assert isinstance(kwargs, dict)
    assert kwargs.get("api_key") == "test_key"
    assert kwargs.get("model_name") == "test_model"
    assert kwargs.get("max_tokens") == max_tokens
    assert "temperature" not in kwargs


def test_to_kwargs_with_argument_mapping(max_tokens: int) -> None:
    """Test to_kwargs with argument mapping."""
    config = ModelConfig(
        api_key="test_key",
        model_name="test_model",
        max_tokens=max_tokens,
    )

    class NewSpec(TypedDict, total=False):
        apiKey: str
        modelName: str
        max_tokens: int

    kwargs = config.to_kwargs(
        specification=NewSpec,
        argument_mapping={
            "api_key": "apiKey",
            "model_name": "modelName",
        },
    )
    assert kwargs.get("apiKey") == "test_key"
    assert kwargs.get("modelName") == "test_model"
    assert kwargs.get("max_tokens") == max_tokens
    assert "api_key" not in kwargs
    assert "model_name" not in kwargs


def test_from_dict(max_tokens: int) -> None:
    """Test creating config from dictionary."""
    config_dict: ModelConfigTD = {
        "api_key": "test_key",
        "model_name": "test_model",
        "max_tokens": max_tokens,
    }

    config = ModelConfig.from_dict(config_dict)
    assert config.api_key == "test_key"
    assert config.model_name == "test_model"
    assert config.max_tokens == max_tokens


def test_from_dict_instance_or_none() -> None:
    """Test from_dict_instance_or_none with various inputs."""
    # Test with None
    config = ModelConfig.from_dict_instance_or_none(None)
    assert isinstance(config, ModelConfig)
    assert config.api_key is CTUS_NOT_GIVEN

    # Test with dict
    config_dict: ModelConfigTD = {
        "api_key": "test_key",
        "model_name": "test_model",
    }
    config = ModelConfig.from_dict_instance_or_none(config_dict)
    assert isinstance(config, ModelConfig)
    assert config.api_key == "test_key"

    # Test with existing instance
    existing_config = ModelConfig(api_key="existing_key")
    config = ModelConfig.from_dict_instance_or_none(existing_config)
    assert config is existing_config


def test_apply_config_inplace(max_tokens: int) -> None:
    """Test applying config in place."""
    config = ModelConfig(
        api_key="original_key",
        model_name="original_model",
    )

    new_config = ModelConfig(
        model_name="new_model",
        max_tokens=max_tokens,
    )

    config.apply_config(new_config, inplace=True)
    assert config.api_key == "original_key"  # Unchanged
    assert config.model_name == "new_model"  # Updated
    assert config.max_tokens == max_tokens  # Added


def test_apply_config_new_instance(max_tokens: int) -> None:
    """Test applying config to create new instance."""
    original_config = ModelConfig(
        api_key="original_key",
        model_name="original_model",
    )

    new_config = ModelConfig(
        model_name="new_model",
        max_tokens=max_tokens,
    )

    updated_config = original_config.apply_config(new_config)
    assert updated_config is not original_config
    assert updated_config.api_key == "original_key"
    assert updated_config.model_name == "new_model"
    assert updated_config.max_tokens == max_tokens


def test_apply_config_with_dict(max_tokens: int) -> None:
    """Test applying config with dictionary."""
    config = ModelConfig(
        api_key="original_key",
        model_name="original_model",
    )

    new_config_dict: ModelConfigTD = {
        "model_name": "new_model",
        "max_tokens": max_tokens,
    }

    updated_config = config.apply_config(new_config_dict)
    assert updated_config.api_key == "original_key"
    assert updated_config.model_name == "new_model"
    assert updated_config.max_tokens == max_tokens


def test_hierarchical_configuration(
    max_tokens: int, temperature: float
) -> None:
    """Test hierarchical configuration with multiple levels."""
    # Base configuration
    base_config = ModelConfig(
        api_key="base_key",
        model_name="base_model",
        temperature=temperature,
    )

    # First level override
    first_level = base_config.apply_config(
        ModelConfig(
            model_name="first_level_model",
            max_tokens=max_tokens,
        )
    )

    # Second level override
    second_level = first_level.apply_config(
        ModelConfig(
            temperature=temperature + 0.1,
            computer_use_mode=True,
        )
    )

    assert second_level.api_key == "base_key"  # From base
    assert second_level.model_name == "first_level_model"  # From first level
    assert second_level.max_tokens == max_tokens  # From first level
    assert second_level.temperature == temperature + 0.1  # From second level
    assert second_level.computer_use_mode is True  # From second level
