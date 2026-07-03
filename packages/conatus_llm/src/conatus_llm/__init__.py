"""The conatus LLM provider layer (models, prompts, responses, backends)."""

from conatus_llm.inputs_outputs.messages import UserAIMessage
from conatus_llm.inputs_outputs.prompt import AIPrompt

__all__: list[str] = ["AIPrompt", "UserAIMessage"]

try:
    from conatus_llm.open_ai import OpenAIModel

    __all__ += ["OpenAIModel"]
except ModuleNotFoundError:  # pragma: no cover
    # Only swallow if it's the OpenAI client library that's missing
    pass
except ImportError:  # pragma: no cover
    # Any other import-time problem (typo, syntax error, circular) bubbles up
    raise
