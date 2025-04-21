"""Module to retrieve [`BaseAIModel`][conatus.models.base.BaseAIModel]s."""
# ruff: noqa: PLC0415 # Fine to import inside a function

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from conatus.models.names import (
    ModelName,
    ModelType,
    ProviderName,
    unclean_model_names_to_model_name,
)

if TYPE_CHECKING:
    from conatus.models.base import BaseAIModel
    from conatus.models.config import ModelConfig, ModelConfigTD


def get_model_from_provider(
    provider_name: ProviderName,
    model_name: ModelName | None = None,
    model_config: ModelConfig | ModelConfigTD | None = None,
    *,
    model_type: ModelType | None = None,
) -> BaseAIModel:
    """Get a model from a provider and a name.

    !!! warning "Don't call this function often"

        This function will make some imports after being called. There's no
        real way around this, since we don't want to call every optional
        AI provider library just to get a model name.

        Use this function sparingly.

    Args:
        provider_name: The name of the provider.
        model_name: The name of the model.
        model_config: The configuration for the model.
        model_type: The type of model to use. Useful if you need to
            differentiate between different types of models (e.g. chat,
            computer use, reasoning).

    Returns:
        The model, with the proper provider class

    Raises:
        ValueError: If the provider name is unknown.
    """
    if provider_name == "openai":
        from conatus.models.open_ai import OpenAIModel

        model_name = model_name or OpenAIModel.default_model_name(model_type)

        return OpenAIModel(
            model_name=model_name.split(":")[1]
            if (model_name and ":" in model_name)
            else model_name,
            model_config=model_config,
        )
    if provider_name == "anthropic":
        from conatus.models.anthropic import AnthropicAIModel

        model_name = model_name or AnthropicAIModel.default_model_name(
            model_type
        )

        return AnthropicAIModel(
            model_name=model_name.split(":")[1]
            if (model_name and ":" in model_name)
            else model_name,
            model_config=model_config,
        )
    if provider_name == "google":
        from conatus.models.google import GoogleAIModel

        model_name = model_name or GoogleAIModel.default_model_name(model_type)

        return GoogleAIModel(
            model_name=model_name.split(":")[1]
            if (model_name and ":" in model_name)
            else model_name,
            model_config=model_config,
        )
    msg = f"Unknown provider name: {provider_name}"
    raise ValueError(msg)


def get_model_from_name(
    model_name: str,
    model_config: ModelConfig | ModelConfigTD | None = None,
) -> BaseAIModel:
    """Get a model from a name.

    !!! warning "Don't call this function often"

        This function will make some imports after being called. There's no
        real way around this, since we don't want to call every optional
        AI provider library just to get a model name.

        Use this function sparingly.

    Args:
        model_name: The name of the model.
        model_config: The configuration for the model.

    Returns:
        The model, with the proper provider class.

    Raises:
        ValueError: If the model name is unknown.
    """
    if model_name in unclean_model_names_to_model_name:
        model_name = unclean_model_names_to_model_name[model_name]
    model_name = cast("ModelName", model_name)
    if model_name.startswith("openai:"):
        return get_model_from_provider(
            provider_name="openai",
            model_name=model_name,
            model_config=model_config,
        )
    if model_name.startswith("anthropic:"):
        return get_model_from_provider(
            provider_name="anthropic",
            model_name=model_name,
            model_config=model_config,
        )
    if model_name.startswith("google:"):
        return get_model_from_provider(
            provider_name="google",
            model_name=model_name,
            model_config=model_config,
        )
    msg = f"Unknown model name: {model_name}"
    raise ValueError(msg)
