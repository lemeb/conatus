"""Module defining the run of a task."""

from dataclasses import dataclass
from typing import Annotated, Literal, TypeAlias

from pydantic import Discriminator

from conatus._types import ParamType
from conatus.recipes.recipe import Recipe

AgentResult: TypeAlias = dict[str, ParamType] | tuple[ParamType] | ParamType


@dataclass
class IncompleteRunData:
    """The data of a run."""

    result: AgentResult | None
    recipe: Recipe | None
    complete: Literal[False] = False


@dataclass
class CompleteRunData:
    """The data of a completed run."""

    result: AgentResult
    recipe: Recipe
    complete: Literal[True] = True


RunData = Annotated[
    IncompleteRunData | CompleteRunData,
    Discriminator("complete"),
]
