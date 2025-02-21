"""Base class for AI interfaces."""

import sys
from abc import ABC, abstractmethod

from conatus.models.base import BaseAIModel
from conatus.models.messages import AIPrompt, AIResponse

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


class BaseAIInterface(ABC):
    """Base class for AI interfaces."""

    model_cls: type[BaseAIModel]
    """The class of the model to use for the AI interface."""

    model: BaseAIModel
    """The model to use for the AI interface."""

    def make_prompt(self) -> AIPrompt:
        """Make the prompt for the AI interface."""
        raise NotImplementedError

    def process_ai_response(self, raw_response: AIResponse) -> AIResponse:
        """Process the AI response."""
        _ = self, raw_response
        raise NotImplementedError

    @abstractmethod
    def run(self) -> None:
        """Run the AI interface."""


class PlanningAIInterface(BaseAIInterface):
    """AI interface for planning."""

    @override
    def run(self) -> None:
        """Run the AI interface."""


class ExecutionAIInterface(BaseAIInterface):
    """AI interface for execution."""

    @override
    def run(self) -> None:
        """Run the AI interface."""
