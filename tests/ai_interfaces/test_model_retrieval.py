"""Testing the BaseAIInterface.retrieve_model method."""

from typing import Literal

import pytest

from conatus_core.agents.ai_interfaces.base import BaseAIInterface
from conatus_core.tasks.config import ConsolidatedTaskConfig
from conatus_llm.anthropic import AnthropicAIModel
from conatus_llm.config import ModelConfig, ModelConfigTD
from conatus_llm.open_ai import OpenAIModel


def test_retrieve_model_with_preferred_model_string() -> None:
    """Test retrieving model with preferred_model as string."""
    task_config = ConsolidatedTaskConfig()
    task_config.user_provided["preferred_model"] = "openai:o1-mini"
    model_config = ModelConfig()

    model = BaseAIInterface.retrieve_model(
        task_config=task_config, model_config=model_config
    )

    assert isinstance(model, OpenAIModel)
    assert model.config.model_name == "o1-mini"


def test_retrieve_model_with_preferred_model_dict() -> None:
    """Test retrieving model with preferred_model as dict."""
    task_config = ConsolidatedTaskConfig()
    task_config.user_provided["preferred_model"] = OpenAIModel(
        ModelConfig(model_name="openai:o1-mini")
    )
    model_config = ModelConfig(model_name="openai:gpt-4o-mini")

    model = BaseAIInterface.retrieve_model(
        task_config=task_config, model_config=model_config
    )

    assert isinstance(model, OpenAIModel)
    assert model.config.model_name == "gpt-4o-mini"


def test_retrieve_model_with_preferred_provider() -> None:
    """Test retrieving model with preferred_provider."""
    task_config = ConsolidatedTaskConfig()
    task_config.user_provided["preferred_provider"] = "anthropic"
    model_config = ModelConfig()
    model_type: Literal["chat"] = "chat"

    model = BaseAIInterface.retrieve_model(
        task_config=task_config,
        model_config=model_config,
        model_type=model_type,
    )

    assert isinstance(model, AnthropicAIModel)


def test_retrieve_model_with_model_config_name() -> None:
    """Test retrieving model with model_name from model_config."""
    task_config = ConsolidatedTaskConfig()
    model_config = ModelConfig(model_name="openai:o1-mini")

    model = BaseAIInterface.retrieve_model(
        task_config=task_config, model_config=model_config
    )

    assert isinstance(model, OpenAIModel)
    assert model.config.model_name == "o1-mini"


def test_retrieve_model_with_model_config_dict_name() -> None:
    """Test retrieving model with model_name from model_config dict."""
    task_config = ConsolidatedTaskConfig()
    model_config: ModelConfigTD = {"model_name": "openai:o1-mini"}

    model = BaseAIInterface.retrieve_model(
        task_config=task_config, model_config=model_config
    )

    assert isinstance(model, OpenAIModel)
    assert model.config.model_name == "o1-mini"


def test_retrieve_model_default_fallback() -> None:
    """Test retrieving model with no preferences falls back to OpenAIModel."""
    task_config = ConsolidatedTaskConfig()
    model_config = ModelConfig()
    model_type: Literal["chat"] = "chat"

    model = BaseAIInterface.retrieve_model(
        task_config=task_config,
        model_config=model_config,
        model_type=model_type,
    )

    assert isinstance(model, OpenAIModel)


def test_retrieve_model_with_invalid_provider() -> None:
    """Test retrieving model with invalid provider raises error."""
    task_config = ConsolidatedTaskConfig()
    task_config.user_provided["preferred_provider"] = "invalid_provider"
    model_config = ModelConfig()

    with pytest.raises(
        ValueError, match="Unknown provider name: invalid_provider"
    ):
        _ = BaseAIInterface.retrieve_model(
            task_config=task_config, model_config=model_config
        )
