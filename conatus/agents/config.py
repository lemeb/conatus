"""Configuration of the agent runs."""

from dataclasses import dataclass, field

from conatus.agents.models.common import get_model
from conatus.agents.models.open_ai import OpenAIModel

DEFAULT_MAX_VAR_REPR_LEN = 300
"""The default maximum length of the string representation of a variable."""


@dataclass
class RunConfig:
    """Run-wide configuration for an agent run."""

    max_var_repr_len: int | None = DEFAULT_MAX_VAR_REPR_LEN
    """The maximum length of the string representation of a variable."""

    default_model: OpenAIModel = field(default_factory=lambda: get_model(None))
    """The default model to use for the agent run."""
