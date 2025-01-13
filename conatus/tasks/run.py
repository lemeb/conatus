"""Module defining the run of a task."""

from dataclasses import dataclass
from typing import Annotated, Literal

from pydantic import Discriminator


@dataclass
class IncompleteRunData:
    """The data of a run."""

    result: str | None

    complete: Literal[False] = False


@dataclass
class CompleteRunData:
    """The data of a completed run."""

    result: str

    complete: Literal[True] = True


RunData = Annotated[
    IncompleteRunData | CompleteRunData,
    Discriminator("complete"),
]
