# conatus/models/__init__.py
"""Module related to AI models."""

__all__: list[str] = []

try:
    from conatus.models.open_ai import OpenAIModel

    __all__ += ["OpenAIModel"]
except ModuleNotFoundError:
    # Only swallow if it's the OpenAI client library that's missing
    pass
except ImportError:
    # Any other import-time problem (typo, syntax error, circular) bubbles up
    raise
