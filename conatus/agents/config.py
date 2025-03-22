"""Configuration of the agent runs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from conatus.models.base import BaseAIModel

DEFAULT_MAX_VAR_REPR_LEN = 300
"""The default maximum length of the string representation of a variable."""


@dataclass
class RunConfig:
    """Run-wide configuration for an agent run."""

    max_var_repr_len: int | None = DEFAULT_MAX_VAR_REPR_LEN
    """The maximum length of the string representation of a variable."""

    maybe_default_model: BaseAIModel | None = None
    """The default model to use for the agent run, if any.

    This attribute should be `None` most of the time. We only fill it when the
    user passes a value for the `model` parameter in the [`Agent`
    ][conatus.agents.base.BaseAgent] constructor; this indicates that the
    user wants to use this model for all the runs of the agent.
    """
