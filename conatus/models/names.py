"""Known model names."""
# pyright: reportImportCycles=false
# ruff: noqa: PLC0415 # Fine to import inside a function

from typing import Literal, cast

from conatus._types import SimpleDict
from conatus.models.base import BaseAIModel
from conatus.models.config import ModelConfig

ProviderName = Literal["openai"]

ModelName = Literal[
    "openai:gpt-4o",
    "openai:gpt-4.5-preview",
    "openai:gpt-4o-mini",
    "openai:gpt-4-turbo",
    "openai:gpt-4",
    "openai:o1-mini",
    "openai:o1",
    "openai:o3-mini",
    "openai:computer-use-preview",
]
"""Known AI model names."""

unclean_model_names_to_model_name: dict[str, ModelName] = {
    "gpt-4o": "openai:gpt-4o",
    "gpt-4o-mini": "openai:gpt-4o-mini",
    "gpt-4.5-preview": "openai:gpt-4.5-preview",
    "gpt-4-turbo": "openai:gpt-4-turbo",
    "gpt-4": "openai:gpt-4",
    "gpt4": "openai:gpt-4",
    "gpt4o": "openai:gpt-4o",
    "o1-mini": "openai:o1-mini",
    "o1": "openai:o1",
    "o3-mini": "openai:o3-mini",
    "computer-use-preview": "openai:computer-use-preview",
}


def get_model_from_provider(
    provider_name: ProviderName,
    model_name: ModelName | None = None,
    model_config: ModelConfig | SimpleDict | None = None,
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

    Returns:
        The model, with the proper provider class

    Raises:
        ValueError: If the provider name is unknown.
    """
    if provider_name == "openai":
        from conatus.models.open_ai import OpenAIModel

        return OpenAIModel(
            model_name=model_name.split(":")[1] if model_name else None,
            config=model_config,
        )
    msg = f"Unknown provider name: {provider_name}"  # pyright: ignore[reportUnreachable]
    raise ValueError(msg)


def get_model_from_name(
    model_name: str,
    model_config: ModelConfig | SimpleDict | None = None,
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
    msg = f"Unknown model name: {model_name}"
    raise ValueError(msg)
