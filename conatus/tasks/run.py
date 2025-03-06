"""Module defining the run of a task."""

from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import Discriminator

from conatus.recipes.recipe import Recipe
from conatus.runtime.variable import RuntimeVariable


@dataclass
class IncompleteRunData:
    """The data of a run."""

    result: dict[str, RuntimeVariable] | None = None
    recipe: Recipe | None = None
    complete: Literal[False] = False


@dataclass
class CompleteRunData:
    """The data of a completed run."""

    result: dict[str, RuntimeVariable]
    recipe: Recipe
    complete: Literal[True] = True
    cost: float = 0.0


RunData = Annotated[
    IncompleteRunData | CompleteRunData,
    Discriminator("complete"),
]
