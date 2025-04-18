"""Test the Google model."""

import pytest

from conatus.models.google.google import GoogleAIModel


def test_google_model_types_default_model_name() -> None:
    """Test the Google model types default model name."""

    model = GoogleAIModel(model_type="chat")
    assert model.config.model_name == "gemini-2.5-pro-preview-03-25"

    model = GoogleAIModel(model_type="execution")
    assert model.config.model_name == "gemini-2.5-flash-preview-04-17"

    model = GoogleAIModel(model_type="reasoning")
    assert model.config.model_name == "gemini-2.5-pro-preview-03-25"

    with pytest.raises(
        ValueError, match="Google does not support computer use models"
    ):
        _ = GoogleAIModel(model_type="computer_use")
