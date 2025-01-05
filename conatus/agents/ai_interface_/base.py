"""Base class for AI interfaces."""

from abc import ABC

from conatus.agents.models.base import BaseAIModel


class BaseAIInterface(ABC):
    """Base class for AI interfaces."""

    model_cls: type[BaseAIModel]
    """The class of the model to use for the AI interface."""

    model: BaseAIModel
    """The model to use for the AI interface."""
