"""Module defining the instructions."""

import json
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass

from conatus_common._types import TypeOfType
from conatus_common.common_types import JSONType
from toolslurp.action import Action

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


class RecipeExpression(ABC):
    """An expression in the recipe.

    This is the base class for all expressions in the recipe. Each type of
    expression must implement the [`to_python_string`
    ][conatus_core.recipes.instruction.RecipeExpression.to_python_string]
    method,
    so that we can generate Python code that can be read.
    """

    @abstractmethod
    def to_python_string(self) -> str:
        """Convert the expression to a Python string."""


@dataclass
class VariableReference(RecipeExpression):
    """A variable reference.

    This is a reference to a variable in the recipe.
    """

    name: str
    """The name of the variable."""

    type_hint_str: str
    """The type hint of the variable."""

    raw_type_hint: TypeOfType
    """The raw type hint of the variable."""

    @override
    def to_python_string(self, with_type_hint: bool = False) -> str:
        """Convert the variable reference to a Python string.

        Args:
            with_type_hint: If True, the type hint will be included.
                Defaults to False.

        Returns:
            The Python string representation of the variable reference.
        """
        if with_type_hint:
            return f"{self.name}: {self.type_hint_str}"
        return f"{self.name}"


@dataclass
class LiteralExpression(RecipeExpression):
    """A literal expression.

    Because of constraints related to writing recipes, we require that the
    value of the literal expression is a JSON-serializable value.
    """

    value: JSONType
    """The value of the literal expression.

    It needs to be a JSON-serializable value.
    """

    @override
    def to_python_string(self) -> str:
        """Convert the literal expression to a Python string.

        Returns:
            The Python string representation of the literal expression.
        """
        return f"{json.dumps(self.value)}"


@dataclass
class ActionCall(RecipeExpression):
    """An action call.

    Composed of an [`Action`][toolslurp.action.Action] and its
    parameters. For now, the parameters are just a dictionary of strings to
    [`LiteralExpression`][conatus_core.recipes.instruction.LiteralExpression] or
    [`VariableReference`][conatus_core.recipes.instruction.VariableReference].
    """

    action: Action
    """The action to call."""

    params: dict[str, LiteralExpression | VariableReference]
    """The parameters of the action call."""

    @override
    def to_python_string(self) -> str:
        """Convert the action call to a Python string.

        Returns:
            The Python string representation of the action call.
        """
        return (
            f"{self.action.name}("
            + ", ".join(
                [
                    f"{param_name}={param_value.to_python_string()}"
                    for param_name, param_value in self.params.items()
                ]
            )
            + ")"
        )


@dataclass
class AssignmentInstruction(RecipeExpression):
    """Simple assignment instruction.

    This is the simplest instruction in the book: it assigns a value to a
    variable from a function call or a literal expression.
    """

    targets: list[VariableReference] | None
    """The targets of the assignment.

    If None, no variable is assigned.
    """

    source: LiteralExpression | ActionCall
    """The source of the assignment."""

    @override
    def to_python_string(self) -> str:
        """Convert the instruction to a Python string.

        Returns:
            The Python string representation of the instruction.
        """
        match self.targets:
            case None:
                return f"{self.source.to_python_string()}"
            case _:
                python_string = ""
                python_string += ", ".join(
                    [
                        target.to_python_string(with_type_hint=True)
                        for target in self.targets
                    ]
                )
                python_string += f" = {self.source.to_python_string()}"
                return python_string


Instruction = AssignmentInstruction
"""The type alias for an instruction.

For now, it is just an alias for [`AssignmentInstruction`
][conatus_core.recipes.instruction.AssignmentInstruction], but it will be
extended in the future.
"""
