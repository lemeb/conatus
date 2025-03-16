"""Module related to AI models."""

try:
    from conatus.models.open_ai import (
        OpenAIModel,  # pyright: ignore[reportUnusedImport]
    )

    __all__ = ["OpenAIModel"]
except ImportError:  # openai package not installed
    __all__ = []
