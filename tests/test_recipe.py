"""Tests for the recipe module."""

from typing import Annotated

from conatus.actions.decorators import action
from conatus.recipes.instruction import (
    ActionCall,
    AssignmentInstruction,
    LiteralExpression,
    VariableReference,
)


def test_assignment_instruction_simple() -> None:
    """Test the AssignmentInstruction class."""
    assignment = AssignmentInstruction(
        targets=[
            VariableReference(
                "x",
                type_hint_str="int",
                raw_type_hint=Annotated[int, "Something"],
            )
        ],
        source=LiteralExpression(value=1),
    )
    assert assignment.to_python_string() == "x: int = 1"


def test_assignment_instruction_no_target() -> None:
    """Test the AssignmentInstruction class with no target."""
    assignment = AssignmentInstruction(
        targets=None,
        source=LiteralExpression(value=1),
    )
    assert assignment.to_python_string() == "1"


@action
def ok_action(some_arg: int | None = None) -> int:
    """An action that returns 1.

    Args:
        some_arg: An optional argument.

    Returns:
        The sum of 1 and the value of `some_arg`.
    """
    return 1 + (some_arg or 0)


def test_ok_action() -> None:
    """Test the ok_action function."""
    assert ok_action() == 1
    assert ok_action(1) == 1 + 1


def test_assignment_instruction_action_call() -> None:
    """Test the AssignmentInstruction class with an action call."""
    assignment = AssignmentInstruction(
        targets=[
            VariableReference(
                "x",
                type_hint_str="int",
                raw_type_hint=Annotated[int, "Something else"],
            )
        ],
        source=ActionCall(action=ok_action, params={}),
    )
    assert assignment.to_python_string() == "x: int = ok_action()"


def test_assignment_instruction_action_call_with_arg() -> None:
    assignment = AssignmentInstruction(
        targets=[
            VariableReference(
                "x",
                type_hint_str="int",
                raw_type_hint=Annotated[int, "Something different"],
            )
        ],
        source=ActionCall(
            action=ok_action, params={"some_arg": LiteralExpression(value=1)}
        ),
    )
    assert assignment.to_python_string() == "x: int = ok_action(some_arg=1)"


def test_assignment_instruction_action_call_with_arg_var_ref() -> None:
    assignment = AssignmentInstruction(
        targets=[
            VariableReference(
                "x",
                type_hint_str="int",
                raw_type_hint=Annotated[int, "Something the same"],
            )
        ],
        source=ActionCall(
            action=ok_action,
            params={
                "some_arg": VariableReference(
                    "y", type_hint_str="int", raw_type_hint=int
                )
            },
        ),
    )
    assert assignment.to_python_string() == "x: int = ok_action(some_arg=y)"
