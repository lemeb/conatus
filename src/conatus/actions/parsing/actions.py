"""Utilities for parsing actions."""

from __future__ import annotations

from typing import TYPE_CHECKING

from conatus.actions.decorators import convert_to_action
from conatus.actions.preloaded.standard_actions import terminate
from conatus.actions.raw_action import RawAction
from conatus.actions.starter_packs import ActionStarterPack, convert_to_actions
from conatus_common.errors import EmptyActionListError
from conatus_common.logger import logger

if TYPE_CHECKING:
    from collections import OrderedDict
    from collections.abc import Collection, Sequence

    from conatus.actions.action import Action
    from conatus.actions.raw_action import RawAction
    from conatus_common._types import TypeOfType


def add_termination_action(
    existing_actions: list[Action],
    expected_outputs: OrderedDict[str, tuple[TypeOfType, str]],
) -> list[Action]:
    """Add the termination action to the list of actions.

    Args:
        existing_actions: The list of actions to which we will add the
            termination action.
        expected_outputs: The expected outputs of the task. The keys are
            the names of the outputs, and the values are a tuple
            containing the type of the output and its description.

    Returns:
        The list of actions with the termination action added.
    """
    termination_action = terminate(expected_outputs)
    return [*existing_actions, termination_action]


def process_user_provided_actions(
    user_provided_actions: Collection[RawAction]
    | Sequence[RawAction]
    | ActionStarterPack,
    *,
    accepts_empty_actions_parameter: bool,
) -> list[Action]:
    """Normalize the values of the 'actions' parameter to a list of actions.

    Note that this function does **not** add the default actions to the
    list of actions.

    Args:
        user_provided_actions: The list of actions, or action-like objects
            that need to be cast to actions.
        accepts_empty_actions_parameter: Whether the task accepts an empty
            list of actions.

    Returns:
        The list of actions instances.

    Raises:
        EmptyActionListError: If the list of actions is empty and the task
            does not accept empty lists of actions.
    """
    new_actions_list: list[Action] = []

    # We prepare the groundwork for the warning message in case at least
    # one action is not retrievable.
    at_least_one_not_retrievable = False
    msg = ""

    maybe_actions = (
        user_provided_actions.actions
        if isinstance(user_provided_actions, ActionStarterPack)
        else user_provided_actions
    )

    if not accepts_empty_actions_parameter and len(maybe_actions) == 0:
        msg = (
            "You provided an empty list of actions. "
            "Please provide at least one action."
        )
        raise EmptyActionListError(msg)

    for i, maybe_action in enumerate(maybe_actions):
        # Adding starter packs to the list of actions
        if isinstance(maybe_action, ActionStarterPack):
            new_actions_list.extend(maybe_action.actions)
            continue

        # Convert the maybe_action to an action
        new_action = convert_to_action(maybe_action)
        new_actions_list.append(new_action)

        # We add the warnings to the message in case at least one action is
        # not retrievable.
        new_msg = new_action.get_maybe_recipe_retrievability_warnings(
            i=i, with_first_message=(i == 0)
        )
        logger.debug(new_msg)
        # Each action's block must be newline-separated, otherwise the next
        # action's bullet runs onto the previous line ("...to a file.- foo").
        msg += (new_msg + "\n") if new_msg is not None else ""
        at_least_one_not_retrievable = (
            True if new_msg is not None else at_least_one_not_retrievable
        )

    if at_least_one_not_retrievable:
        logger.warning(msg + "\n")

    # Add default actions
    return new_actions_list


def add_additional_and_default_actions(
    user_provided_actions: list[Action],
    additional_actions: list[RawAction] | ActionStarterPack | None = None,
    *extra_actions: RawAction,
) -> list[Action]:
    """Add the additional and default actions to the list of actions.

    Args:
        user_provided_actions: The list of actions provided by the user.
        additional_actions: The additional actions to add to the list of
            actions. We expect this to be the product of the
            [`additional_actions`][conatus.tasks.base.BaseTask.additional_actions]
            method.
        extra_actions: The extra actions to add to the list of actions. This
            is really a last resort, and should be used sparingly.

    Returns:
        The list of actions.
    """
    # Adding the actions defined in the task
    task_defined_actions: list[Action] = []
    if additional_actions is not None:
        processed_additional_actions = (
            additional_actions.actions
            if isinstance(additional_actions, ActionStarterPack)
            else additional_actions
        )
        task_defined_actions.extend(
            convert_to_actions(processed_additional_actions)
        )
    task_defined_actions.extend(convert_to_actions(extra_actions))

    # Return all of that
    return [*user_provided_actions, *task_defined_actions]
