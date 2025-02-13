"""Base class for AI interfaces."""

import sys
from abc import ABC, abstractmethod

from conatus.models.base import BaseAIModel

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
