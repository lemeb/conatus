"""Module defining the run of a task."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Annotated, Literal

from pydantic import Discriminator

if TYPE_CHECKING:
    from collections import OrderedDict

    from conatus_core.recipes.recipe import Recipe
    from conatus_core.runtime.variable import RuntimeVariable


@dataclass
class IncompleteRunData:
    """The data of a run."""

    result: dict[str, RuntimeVariable] | None = None
    recipe: Recipe | None = None
    complete: Literal[False] = False


@dataclass
class CompleteRunData:
    """The data of a completed run."""

    result: OrderedDict[str, RuntimeVariable]
    recipe: Recipe
    complete: Literal[True] = True
    cost: float = 0.0


RunData = Annotated[
    IncompleteRunData | CompleteRunData,
    Discriminator("complete"),
]
