"""Tests for the starter packs module."""

# Fine to use `_action_function` here because we are testing the starter packs
# module.
# pyright: reportPrivateUsage=false
from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from conatus.actions.action import Action
from conatus.actions.starter_packs import ActionStarterPack, convert_to_actions

if TYPE_CHECKING:
    from collections.abc import Callable


def test_convert_to_actions_with_iterable() -> None:
    """Test converting an iterable of raw actions."""

    # Create some test actions
    def action1() -> None:
        pass  # pragma: no cover

    def action2() -> None:
        pass  # pragma: no cover

    raw_actions = [action1, action2]
    actions = convert_to_actions(raw_actions)

    assert len(actions) == 1 + 1
    assert all(isinstance(action, Action) for action in actions)
    assert actions[0]._action_function == action1
    assert actions[1]._action_function == action2


def test_convert_to_actions_with_starter_pack() -> None:
    """Test converting an ActionStarterPack."""

    # Create some test actions
    def action1() -> None:
        pass  # pragma: no cover

    def action2() -> None:
        pass  # pragma: no cover

    starter_pack = ActionStarterPack(action1, action2)
    actions = convert_to_actions(starter_pack)

    assert len(actions) == 1 + 1
    assert all(isinstance(action, Action) for action in actions)
    assert actions[0]._action_function == action1
    assert actions[1]._action_function == action2


def test_convert_to_actions_with_singleton() -> None:
    """Test converting a single raw action."""

    def action1() -> None:
        pass  # pragma: no cover

    actions = convert_to_actions(action1)

    assert len(actions) == 1
    assert isinstance(actions[0], Action)
    assert actions[0]._action_function == action1


def test_convert_to_actions_with_nested_starter_packs() -> None:
    """Test converting nested ActionStarterPacks."""

    def action1() -> None:
        pass  # pragma: no cover

    def action2() -> None:
        pass  # pragma: no cover

    def action3() -> None:
        pass  # pragma: no cover

    inner_pack = ActionStarterPack(action1, action2)
    outer_pack = ActionStarterPack(inner_pack, action3)
    actions = convert_to_actions(outer_pack)

    assert len(actions) == 1 + 1 + 1
    assert all(isinstance(action, Action) for action in actions)
    assert actions[0]._action_function == action1
    assert actions[1]._action_function == action2
    assert actions[2]._action_function == action3


def test_convert_to_actions_with_mixed_types() -> None:
    """Test converting a mix of raw actions and starter packs."""

    def action1() -> None:
        pass  # pragma: no cover

    def action2() -> None:
        pass  # pragma: no cover

    def action3() -> None:
        pass  # pragma: no cover

    pack: ActionStarterPack = ActionStarterPack(action1)
    raw_actions: list[ActionStarterPack | Callable[[], None]] = [
        pack,
        action2,
        action3,
    ]
    actions = convert_to_actions(raw_actions)

    assert len(actions) == 1 + 1 + 1
    assert all(isinstance(action, Action) for action in actions)
    assert actions[0]._action_function == action1
    assert actions[1]._action_function == action2
    assert actions[2]._action_function == action3


def test_convert_to_actions_with_empty_iterable() -> None:
    """Test converting an empty iterable."""
    actions = convert_to_actions([])
    assert len(actions) == 0


def test_convert_to_actions_with_invalid_type() -> None:
    """Test converting an invalid type."""
    with pytest.raises(TypeError):
        _ = convert_to_actions(123)  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
