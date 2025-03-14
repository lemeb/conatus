"""Known model names."""

from typing import Literal

# hi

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
