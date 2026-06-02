"""Known model names."""

from __future__ import annotations

from typing import Literal

ProviderName = Literal["openai", "anthropic", "google", "other"]
"""Known AI provider names.

This is used to determine which AI provider to use, and should be used by
other classes to customize their behavior based on the provider.
"""

ModelName = Literal[
    "openai:gpt-4o",
    "openai:gpt-4.5-preview",
    "openai:gpt-4o-mini",
    "openai:gpt-4-turbo",
    "openai:gpt-4",
    "openai:gpt-4.1",
    "openai:gpt-4.1-mini",
    "openai:gpt-4.1-nano",
    "openai:o1-mini",
    "openai:o1",
    "openai:o1-pro",
    "openai:o3-mini",
    "openai:o3",
    "openai:o4-mini",
    "openai:gpt-5.5",
    "openai:gpt-5.4-mini",
    "openai:gpt-5.4-nano",
    "openai:computer-use-preview",
    "anthropic:claude-3-7-sonnet-latest",
    "anthropic:claude-3-7-sonnet-20250219",
    "anthropic:claude-3-5-haiku-latest",
    "anthropic:claude-3-5-haiku-20241022",
    "anthropic:claude-3-5-sonnet-latest",
    "anthropic:claude-3-5-sonnet-20241022",
    "anthropic:claude-3-5-sonnet-20240620",
    "google:gemini-2.5-pro-preview-03-25",
    "google:gemini-2.5-flash-preview-04-17",
    "google:gemini-2.0-flash-lite",
    "google:gemini-2.0-flash",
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
    "gpt-4.1": "openai:gpt-4.1",
    "gpt-4.1-mini": "openai:gpt-4.1-mini",
    "gpt-4.1-nano": "openai:gpt-4.1-nano",
    "o3-mini": "openai:o3-mini",
    "o3": "openai:o3",
    "o4-mini": "openai:o4-mini",
    "o1-pro": "openai:o1-pro",
    "gpt-5.5": "openai:gpt-5.5",
    "gpt-5.4-mini": "openai:gpt-5.4-mini",
    "gpt-5.4-nano": "openai:gpt-5.4-nano",
    "computer-use-preview": "openai:computer-use-preview",
    "claude-3-7-sonnet": "anthropic:claude-3-7-sonnet-latest",
    "claude-3-7-sonnet-20250219": "anthropic:claude-3-7-sonnet-20250219",
    "claude-3-7-sonnet-latest": "anthropic:claude-3-7-sonnet-latest",
    "claude-3-5-sonnet-20241022": "anthropic:claude-3-5-sonnet-20241022",
    "claude-3-5-sonnet-20240620": "anthropic:claude-3-5-sonnet-20240620",
    "claude-3-5-sonnet": "anthropic:claude-3-5-sonnet-latest",
    "claude-3-5-sonnet-latest": "anthropic:claude-3-5-sonnet-latest",
    "claude-3-5-haiku-20241022": "anthropic:claude-3-5-haiku-20241022",
    "claude-3-5-haiku-latest": "anthropic:claude-3-5-haiku-latest",
    "claude-3-5-haiku": "anthropic:claude-3-5-haiku-latest",
    "claude-3-5": "anthropic:claude-3-5-sonnet-latest",
    "claude-3-7": "anthropic:claude-3-7-sonnet-latest",
    "gemini-2.5-pro": "google:gemini-2.5-pro-preview-03-25",
    "gemini-2.5-flash": "google:gemini-2.5-flash-preview-04-17",
    "gemini-2.0-flash-lite": "google:gemini-2.0-flash-lite",
    "gemini-2.0-flash": "google:gemini-2.0-flash",
}

ModelType = Literal["execution", "chat", "computer_use", "reasoning"]
"""The types of models that can be used.

This is used to determine which model to use for a given task.
"""
