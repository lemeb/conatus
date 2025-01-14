"""Base class for AI interfaces."""

from abc import ABC, abstractmethod
from typing import override

from conatus.agents.models.base import BaseAIModel


class BaseAIInterface(ABC):
    """Base class for AI interfaces."""

    model_cls: type[BaseAIModel]
    """The class of the model to use for the AI interface."""

    model: BaseAIModel
    """The model to use for the AI interface."""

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
