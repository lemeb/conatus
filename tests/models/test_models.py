"""Testing the models."""

# pyright: reportPrivateUsage=false

import os

import pytest

from conatus.models.config import ModelConfig
from conatus.models.open_ai.open_ai import OpenAIModel
from conatus.models.retrieval import (
    get_model_from_name,
    get_model_from_provider,
)
from conatus_common._types import NotGiven


def test_not_given() -> None:
    """Test the NotGiven class."""
    assert bool(NotGiven()) is False
    assert repr(NotGiven()) == "NOT_GIVEN"


def test_models_names() -> None:
    os.environ["OPENAI_API_KEY"] = "sk-proj-1234567890"
    assert (
        get_model_from_provider(
            provider_name="openai", model_name="openai:gpt-4o"
        ).config.model_name
        == "gpt-4o"
    )
    del os.environ["OPENAI_API_KEY"]


def test_model_no_config() -> None:
    os.environ["OPENAI_API_KEY"] = "sk-proj-1234567890"
    OpenAIModel.model_config_cls = None  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]
    model = OpenAIModel()
    assert model.model_config_cls == ModelConfig
    assert isinstance(model.model_config, ModelConfig)
    OpenAIModel.model_config_cls = ModelConfig
    del os.environ["OPENAI_API_KEY"]


###############################################################################
# TESTS GETTING MODELS FROM PROVIDERS / NAMES
###############################################################################


def test_model_names_incorrect() -> None:
    with pytest.raises(ValueError, match="Unknown provider name: noexist"):
        _ = get_model_from_provider(provider_name="noexist")  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]


def test_get_model_from_name() -> None:
    os.environ["OPENAI_API_KEY"] = "sk-proj-1234567890"
    assert get_model_from_name("openai:gpt-4o").config.model_name == "gpt-4o"
    del os.environ["OPENAI_API_KEY"]


def test_get_model_from_name_anthropic() -> None:
    os.environ["ANTHROPIC_API_KEY"] = "sk-ant-api03-1234567890"
    assert (
        get_model_from_name(
            "anthropic:claude-3-5-sonnet-20240620"
        ).config.model_name
        == "claude-3-5-sonnet-20240620"
    )
    del os.environ["ANTHROPIC_API_KEY"]


def test_get_model_from_provider_anthropic() -> None:
    os.environ["ANTHROPIC_API_KEY"] = "sk-ant-api03-1234567890"
    assert (
        get_model_from_provider(
            provider_name="anthropic",
            model_name="anthropic:claude-3-5-sonnet-20240620",
        ).config.model_name
        == "claude-3-5-sonnet-20240620"
    )


def test_get_model_from_unclean_name() -> None:
    os.environ["OPENAI_API_KEY"] = "sk-proj-1234567890"
    assert get_model_from_name("gpt4").config.model_name == "gpt-4"
    del os.environ["OPENAI_API_KEY"]


def test_get_model_from_incorrect_name_fails() -> None:
    with pytest.raises(ValueError, match="Unknown model name: m0d3l"):
        _ = get_model_from_name("m0d3l")


def test_get_model_from_provider_openai() -> None:
    os.environ["OPENAI_API_KEY"] = "sk-proj-1234567890"
    assert (
        get_model_from_provider(
            provider_name="openai", model_name="openai:gpt-4o"
        ).config.model_name
        == "gpt-4o"
    )
    del os.environ["OPENAI_API_KEY"]


def test_get_model_from_provider_google() -> None:
    os.environ["GOOGLE_API_KEY"] = "sk-proj-1234567890"
    assert (
        get_model_from_provider(
            provider_name="google", model_name="google:gemini-2.0-flash"
        ).config.model_name
        == "gemini-2.0-flash"
    )
    del os.environ["GOOGLE_API_KEY"]


def test_get_model_from_name_google() -> None:
    os.environ["GOOGLE_API_KEY"] = "sk-proj-1234567890"
    assert (
        get_model_from_name("google:gemini-2.0-flash").config.model_name
        == "gemini-2.0-flash"
    )
    del os.environ["GOOGLE_API_KEY"]
