"""Module defining the recipes."""

from dataclasses import dataclass, field

from conatus.actions.action import Action
from conatus.recipes.instruction import Instruction


@dataclass
class Recipe:
    """A recipe."""

    instructions: list[Instruction] = field(default_factory=list)
    """The instructions of the recipe."""

    actions: list[Action] = field(default_factory=list)
    """The actions of the recipe."""
