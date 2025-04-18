"""Test the Anthropic model."""

from conatus.models.anthropic.anthropic import AnthropicAIModel


def test_anthropic_model_types_default_model_name() -> None:
    """Test the Anthropic model types default model name."""

    model = AnthropicAIModel(model_type="chat")
    assert model.config.model_name == "claude-3-7-sonnet-latest"

    model = AnthropicAIModel(model_type="execution")
    assert model.config.model_name == "claude-3-7-sonnet-latest"

    model = AnthropicAIModel(model_type="computer_use")
    assert model.config.model_name == "claude-3-7-sonnet-20250219"

    model = AnthropicAIModel(model_type="reasoning")
    assert model.config.model_name == "claude-3-7-sonnet-latest"
