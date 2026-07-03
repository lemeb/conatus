"""Test the starter packs."""

import pytest

from conatus.actions.preloaded.browsing import (
    browser_start,
    browser_start_visible,
)
from conatus.actions.starter_packs import (
    browsing_actions,
    visible_browsing_actions,
)
from toolforge.decorators import action
from toolforge.starter_packs import ActionStarterPack


def test_browsing_actions() -> None:
    two = 2
    assert len(browsing_actions.actions) > two
    assert len(browsing_actions) > two


def test_new_starter_pack() -> None:
    len_browsing_actions = len(browsing_actions.actions)
    starter_pack = ActionStarterPack(
        browsing_actions,
    )
    assert len(starter_pack.actions) == len_browsing_actions
    assert len(starter_pack) == len_browsing_actions


def test_add_starter_packs() -> None:
    starter_pack = ActionStarterPack(
        browsing_actions,
    )
    starter_pack += browsing_actions
    assert len(starter_pack) == len(browsing_actions) * 2


def test_remove_starter_packs() -> None:
    starter_pack = ActionStarterPack(
        browsing_actions,
    )
    starter_pack -= browsing_actions
    assert len(starter_pack) == 0


def test_remove_starter_packs_with_remaining_item() -> None:
    just_browser_start = visible_browsing_actions - browsing_actions
    assert len(just_browser_start) == 1
    assert just_browser_start.actions == [browser_start_visible]


def test_remove_rsub_starter_packs_with_remaining_item() -> None:
    just_browser_start = browsing_actions - visible_browsing_actions
    assert len(just_browser_start) == 1
    assert just_browser_start.actions == [browser_start]


def test_remove_callable_from_starter_pack_fails() -> None:
    def callable_() -> None: ...  # pragma: no cover

    callable_action = action(callable_)

    starter_pack1 = ActionStarterPack(browsing_actions, callable_)

    # This works because callable_ is already in the starter pack
    new_starter_pack = starter_pack1 - callable_
    new_starter_pack2 = callable_ - starter_pack1
    assert new_starter_pack == new_starter_pack2

    with pytest.raises(ValueError, match="not found in starter pack"):
        _ = starter_pack1 - callable_action


def test_add_action_to_starter_pack() -> None:
    @action
    def my_fn() -> None: ...  # pragma: no cover

    starter_pack = ActionStarterPack(
        browsing_actions,
    )
    # Test __add__
    new_starter_pack_1 = my_fn + starter_pack
    # Test __radd__
    new_starter_pack_2 = starter_pack + my_fn

    assert len(new_starter_pack_1) == len(browsing_actions) + 1
    assert len(new_starter_pack_2) == len(browsing_actions) + 1

    # This will work because my_fn is already an action. But if it's
    # a normal function, it will not work.
    assert new_starter_pack_1 == new_starter_pack_2


def test_eq_starter_packs() -> None:
    assert browsing_actions != visible_browsing_actions
    assert browsing_actions != browser_start
    assert browser_start != browsing_actions

    assert hash(browsing_actions - browser_start) == hash(
        visible_browsing_actions - browser_start_visible
    )
