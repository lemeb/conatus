"""Module defining starter packs of actions."""

from __future__ import annotations

import sys
from collections.abc import Iterable
from typing import TYPE_CHECKING, cast

from conatus.actions.decorators import convert_to_action
from conatus.actions.preloaded.browsing import (
    browser_click,
    browser_click_node,
    browser_close,
    browser_cursor_position,
    browser_do_nothing,
    browser_drag,
    browser_get_page_title,
    browser_goto,
    browser_keypress,
    browser_mouse_move,
    browser_mousedown,
    browser_mouseup,
    browser_page_html,
    browser_scroll,
    browser_scroll_precise,
    browser_start,
    browser_start_visible,
    browser_type,
    inspect_at,
    list_clickable_nodes,
)

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from conatus.actions.action import Action, ActionBlueprint
    from conatus.actions.raw_action import RawAction
    from conatus_common._types import FunctionType


class ActionStarterPack:
    """A starter pack, or collection, of actions.

    Starter packs are meant to be used as a substitute to a list of
    [`Action`][conatus.actions.action.Action] or [`ActionBlueprint`
    ][conatus.actions.action.ActionBlueprint] objects in constructors.

    In other words:

    ```python
    from conatus import action, Task
    from conatus.actions.starter_packs import ActionStarterPack

    @action
    def action_0(): ...

    @action
    def action_1(): ...

    # Ok, but a bit verbose
    task = Task(
        description="This is a task",
        name="task",
        actions=[action_0, action_1],
    )

    starter_pack = ActionStarterPack(action_0, action_1)

    # Cleaner
    task = Task(
        description="This is a task",
        name="task",
        actions=starter_pack,
    )
    ```

    This is especially useful to pass browsing actions, which tend to be
    plentiful and not easily remembered.

    Other classes like [`BaseTask`][conatus.tasks.base.BaseTask] will expect
    that the actions are in the form of a list of [`Action`
    ][conatus.actions.action.Action] instances, and that they can be retrieved
    with the [`actions`
    ][conatus.actions.starter_packs.ActionStarterPack.actions] property.

    You can also use:

    - the `+` and `-` operators to add and remove actions from
      the starter pack.
    - the `len` function to get the number of actions in the starter pack.
    """

    def __init__(
        self, *raw_actions: Action | ActionBlueprint | FunctionType | Self
    ) -> None:
        """Initialize the starter pack.

        You just pass the actions you want to include in the starter pack,
        one after the other:

        ```python
        from conatus.actions.starter_packs import ActionStarterPack
        from conatus.actions.preloaded.browsing import (
            browser_close,
            browser_goto,
            browser_start,
        )

        browsing_actions = ActionStarterPack(
            browser_start,
            browser_goto,
            browser_close,
        )
        ```

        Args:
            raw_actions: The actions to include in the starter pack, in
                'raw form', meaning that they can be any of the following:
                - [`Action`][conatus.actions.action.Action]
                - [`ActionBlueprint`][conatus.actions.action.ActionBlueprint]
                - [`FunctionType`][conatus_common._types.FunctionType]
                - [`ActionStarterPack`
                  ][conatus.actions.starter_packs.ActionStarterPack]
        """
        self._actions: list[Action] = []
        for raw_action in raw_actions:
            if isinstance(raw_action, ActionStarterPack):
                self._actions.extend(raw_action.actions)
            else:
                self._actions.append(convert_to_action(raw_action))
        self._actions_with_original: list[
            tuple[Action, Action | ActionBlueprint | FunctionType | Self]
        ] = list(
            zip(
                self._actions,
                raw_actions,
                strict=False,
            )
        )

    @classmethod
    def from_existing(
        cls,
        actions: list[Action],
        actions_with_original: list[
            tuple[Action, Action | ActionBlueprint | FunctionType | Self]
        ],
    ) -> Self:
        """Create a new starter pack from an existing one.

        Args:
            actions: The actions to include in the starter pack.
            actions_with_original: The actions with original to include in the
                starter pack.

        Returns:
            The new starter pack.
        """
        self = cls.__new__(cls)
        self._actions = actions
        self._actions_with_original = actions_with_original
        return self

    @property
    def actions(self) -> list[Action]:
        """The actions in the starter pack."""
        return self._actions

    def __add__(
        self, other: Action | ActionBlueprint | FunctionType | Self
    ) -> Self:
        """Add an action to the starter pack.

        Args:
            other: The action to add to the starter pack.

        Returns:
            The starter pack with the action added.
        """
        if isinstance(other, ActionStarterPack):
            other = cast("Self", other)  # pyright: ignore[reportUnnecessaryCast]
            return self.__class__.from_existing(
                [*self._actions, *other._actions],
                [
                    *self._actions_with_original,
                    *other._actions_with_original,
                ],
            )
        new_action = convert_to_action(other)
        return self.__class__.from_existing(
            [*self._actions, new_action],
            [*self._actions_with_original, (new_action, other)],
        )

    def __radd__(
        self, other: Action | ActionBlueprint | FunctionType | Self
    ) -> Self:
        """Add an action to the starter pack.

        This is the same as [`__add__`
        ][conatus.actions.starter_packs.ActionStarterPack.__add__].

        Args:
            other: The action to add to the starter pack.

        Returns:
            The starter pack with the action added.
        """
        return self.__add__(other)

    def __iadd__(
        self, other: Action | ActionBlueprint | FunctionType | Self
    ) -> Self:
        """Add an action to the starter pack.

        This is the same as [`__add__`
        ][conatus.actions.starter_packs.ActionStarterPack.__add__].

        Args:
            other: The action to add to the starter pack.

        Returns:
            The starter pack with the action added.
        """
        return self.__add__(other)

    def __sub__(
        self, other: Action | ActionBlueprint | FunctionType | Self
    ) -> Self:
        """Remove an action from the starter pack.

        Note that if you pass a class instance, or a function, we will
        do our best effort to remove it from the starter pack, but this
        might not always be possible.

        Args:
            other: The action to remove from the starter pack.

        Returns:
            The starter pack with the action removed.

        Raises:
            ValueError: If the action is not found in the starter pack.
        """
        self_actions = self._actions
        self_actions_with_original = self._actions_with_original
        if isinstance(other, ActionStarterPack):
            other_actions = other.actions
            return self.__class__.from_existing(
                [
                    action
                    for action in self_actions
                    if action not in other_actions
                ],
                [
                    (action, original)
                    for action, original in self_actions_with_original
                    if action not in other_actions
                ],
            )
        detected_action = next(
            (
                action
                for action, original in self._actions_with_original
                if original == other
            ),
            None,
        )
        if detected_action is None:
            msg = f"Action {other} not found in starter pack"
            raise ValueError(msg)
        return self.__class__.from_existing(
            [action for action in self._actions if action != detected_action],
            [
                (action, original)
                for action, original in self._actions_with_original
                if action != detected_action
            ],
        )

    def __rsub__(
        self, other: Action | ActionBlueprint | FunctionType | Self
    ) -> Self:
        """Remove an action from the starter pack.

        This is the same as [`__sub__`
        ][conatus.actions.starter_packs.ActionStarterPack.__sub__].

        Args:
            other: The action to remove from the starter pack.

        Returns:
            The starter pack with the action removed.
        """
        return self.__sub__(other)

    def __isub__(
        self, other: Action | ActionBlueprint | FunctionType | Self
    ) -> Self:
        """Remove an action from the starter pack.

        This is the same as [`__sub__`
        ][conatus.actions.starter_packs.ActionStarterPack.__sub__].

        Args:
            other: The action to remove from the starter pack.

        Returns:
            The starter pack with the action removed.
        """
        return self.__sub__(other)

    def __len__(self) -> int:
        """The number of actions in the starter pack.

        This is the same as the length of the [`actions`
        ][conatus.actions.starter_packs.ActionStarterPack.actions] property.

        Returns:
            The number of actions in the starter pack.
        """
        return len(self._actions)

    @override
    def __eq__(self, other: object) -> bool:
        """Check if two starter packs are equal.

        Args:
            other: The other starter pack to compare to.

        Returns:
            Whether the two starter packs are equal.
        """
        if not isinstance(other, ActionStarterPack):
            return False
        return self._actions == other._actions

    @override
    def __hash__(self) -> int:
        """Hash the starter pack.

        This is the same as the hash of the [`actions`
        ][conatus.actions.starter_packs.ActionStarterPack.actions] property.

        Returns:
            The hash of the starter pack.
        """
        return hash(tuple(self._actions))


def convert_to_actions(
    raw_actions: Iterable[RawAction] | RawAction,
) -> list[Action]:
    """Convert a list of raw actions to a list of actions.

    Args:
        raw_actions: The raw actions to convert. Can be a single raw action,
            or an iterable of raw actions.

    Returns:
        The list of actions.
    """
    actions: list[Action] = []
    if isinstance(raw_actions, Iterable):
        for raw_action in raw_actions:
            if isinstance(raw_action, ActionStarterPack):
                actions.extend(raw_action.actions)
            else:
                actions.append(convert_to_action(raw_action))
    elif isinstance(raw_actions, ActionStarterPack):
        actions.extend(raw_actions.actions)
    # Singleton
    else:
        actions.append(convert_to_action(raw_actions))
    return actions


simple_browsing_actions = ActionStarterPack(
    browser_start,
    browser_goto,
    browser_close,
    browser_click_node,
    browser_keypress,
    browser_scroll,
    browser_type,
)

browsing_actions = ActionStarterPack(
    browser_start,
    browser_goto,
    browser_close,
    browser_get_page_title,
    browser_page_html,
    browser_do_nothing,
    browser_click,
    browser_click_node,
    list_clickable_nodes,
    browser_drag,
    browser_keypress,
    browser_mouse_move,
    browser_mousedown,
    browser_mouseup,
    browser_scroll,
    browser_scroll_precise,
    browser_type,
    browser_cursor_position,
    inspect_at,
)
"""A starter pack of actions for browsing.

Here, the browser is what's called "headless", meaning that it is not
visible. You should use [`visible_browsing_actions`
][conatus.actions.starter_packs.visible_browsing_actions] if you want to
see a visible browser while the task is running.

This starter pack includes the following actions:

- [`browser_start`][conatus.actions.preloaded.browsing.browser_start]
- [`browser_goto`][conatus.actions.preloaded.browsing.browser_goto]
- [`browser_close`][conatus.actions.preloaded.browsing.browser_close]
- [`browser_get_page_title`
    ][conatus.actions.preloaded.browsing.browser_get_page_title]
- [`browser_page_html`][conatus.actions.preloaded.browsing.browser_page_html]
- [`browser_do_nothing`][conatus.actions.preloaded.browsing.browser_do_nothing]
- [`browser_click`][conatus.actions.preloaded.browsing.browser_click]
- [`browser_click_node`
    ][conatus.actions.preloaded.browsing.browser_click_node]
- [`list_clickable_nodes`
    ][conatus.actions.preloaded.browsing.list_clickable_nodes]
- [`browser_drag`][conatus.actions.preloaded.browsing.browser_drag]
- [`browser_keypress`][conatus.actions.preloaded.browsing.browser_keypress]
- [`browser_mouse_move`][conatus.actions.preloaded.browsing.browser_mouse_move]
- [`browser_mousedown`][conatus.actions.preloaded.browsing.browser_mousedown]
- [`browser_mouseup`][conatus.actions.preloaded.browsing.browser_mouseup]
- [`browser_scroll`][conatus.actions.preloaded.browsing.browser_scroll]
- [`browser_scroll_precise`
    ][conatus.actions.preloaded.browsing.browser_scroll_precise]
- [`browser_type`][conatus.actions.preloaded.browsing.browser_type]
- [`inspect_at`][conatus.actions.preloaded.browsing.inspect_at]
"""

visible_browsing_actions = (
    browsing_actions - browser_start + browser_start_visible
)
"""A starter pack of actions for browsing, but with the browser visible.

See [`browsing_actions`][conatus.actions.starter_packs.browsing_actions] for
more information.
"""
