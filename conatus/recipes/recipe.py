"""Module defining the recipes."""

from dataclasses import dataclass, field

from conatus.actions.action import Action
from conatus.runtime.state import (
    RuntimeStateStep,
)


@dataclass
class Recipe:
    """A recipe."""

    steps: list[RuntimeStateStep] = field(default_factory=list)
    """The steps of the recipe."""

    actions: list[Action] = field(default_factory=list)
    """The actions of the recipe."""
