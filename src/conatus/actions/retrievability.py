"""Module defining the retrievability of actions."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, TypeAlias

if TYPE_CHECKING:
    from conatus_common.common_types import JSONType

ActionOriginType: TypeAlias = Literal["subclass", "decorator"]

ReasonWhyNotRetrievable: TypeAlias = Literal[
    "within_locals",
    "within_main",
    "changes_not_json_serializable",
]


@dataclass
class NonRetrievableActionInfo:
    """Information about a non-retrievable action.

    This is the case when the action is not retrievable because it's defined
    in a `<locals>` namespace or because some changes are done to the
    [`Action`][conatus.actions.action.Action] that makes it non retrievable
    because some configuration values are not JSON serializable.
    """

    origin_type: ActionOriginType
    """The origin of the action.

    Can be either:
    - "subclass": The action was created through a subclass of `Action`.
    - "decorator": The action was a function decorated with `@action` or passed
        to the `action` function.
    """

    recipe_retrievable: Literal[False]
    """The action is not retrievable.

    For more information, see [`RetrievableActionInfo.recipe_retrievable`
    ][conatus.actions.action.RetrievableActionInfo.recipe_retrievable].
    """

    reason_why_not_retrievable: ReasonWhyNotRetrievable
    """The reason why the action is not retrievable.

    For more information, see
    [`NonRetrievableActionInfo.reason_why_not_retrievable`
    ][conatus.actions.action.NonRetrievableActionInfo.reason_why_not_retrievable].
    """

    origin_module: str
    """The module where the action was originally defined.

    For more information, see [`RetrievableActionInfo.origin_module`
    ][conatus.actions.action.RetrievableActionInfo.origin_module].
    """

    origin_qualname: str
    """The fully qualified name of the action as originally defined.

    For more information, see [`RetrievableActionInfo.origin_qualname`
    ][conatus.actions.action.RetrievableActionInfo.origin_qualname].
    """


@dataclass
class RetrievabilityInstructions:
    """Instructions to retrieve the action."""

    imports: list[str]
    """The imports needed to retrieve the action.

    The list is structured such that you want to do
    `from {imports[:-2]} import {imports[-1]}`
    """

    qualname: str
    """The qualified name of the action after the imports have been executed."""

    changes: str
    """The changes to the action that need to be made.

    The changes are serialized as a JSON string.

    This string might be `{}` if no changes are needed, and might contain
    values if the action is a result of a [`with_config`
    ][conatus.actions.action.Action.with_config] call or if the user has
    changed the attributes of the action.
    """

    def to_python_lines(self) -> tuple[str, str | None]:
        """Convert the retrievability instructions to a Python string.

        Returns:
            A tuple of two strings:
            - The import line
            - The changes line
        """
        import_str = f"from {'.'.join(self.imports)} import {self.qualname}"
        if self.changes != "{}":
            changes_dict: dict[str, JSONType] = json.loads(self.changes)  # pyright: ignore[reportAny]
            changes_str = (
                f"{self.qualname} = {self.qualname}."
                "with_config("
                + ", ".join(
                    [
                        f"{key}={json.dumps(value)}"
                        for key, value in changes_dict.items()
                    ]
                )
                + ")"
            )
            return import_str, changes_str
        return import_str, None


@dataclass
class RetrievableActionInfo:
    """Information about a retrievable action.

    It should be the default case that [`Action`][conatus.actions.action.Action]
    instances are retrievable, in that we can close the Python runtime,
    re-open it, and still be able to retrieve the action by running an import
    and changing its configuration parameters.

    In this case:
    * `recipe_retrievable` is `True`
    * `reason_why_not_retrievable` is `None`
    * `origin_module` is the module where the action was originally defined
    * `origin_qualname` is the fully qualified name of the action as originally
      defined

    Sometimes, the action is not retrievable. This happens, for example, if
    the action is defined in a `<locals>` namespace. In this case, [`Action`
    ][conatus.actions.action.Action] will use the [`NonRetrievableActionInfo`]
    class to store the information about the action.
    """

    origin_type: ActionOriginType
    """The origin of the action.

    Can be either:
    - "subclass": The action was created through a subclass of `Action`.
    - "decorator": The action was a function decorated with `@action` or passed
        to the `action` function.
    """

    recipe_retrievable: Literal[True]
    """Whether the action is retrievable in recipes.

    This is evaluated based on whether the action can be imported like a normal
    Python function or class. In other words, it will *not* be retrievable if:
    - The action is part of a <locals> namespace (e.g. a function defined inside
      another function).
    - The action is defined in the Python REPL / a Jupyter notebook.
    """

    reason_why_not_retrievable: None
    """The reason why the action is not retrievable in recipes.

    This attribute is set if `_recipe_retrievable` is False, and contains
    information about why the action is not retrievable. If the action is
    retrievable, this attribute is None.
    """

    origin_module: str
    """The module where the action was originally defined.

    To be more precise:

    - If the action was created through a subclass of `Action`, this will be
      the module where the subclass was defined.
    - If the action was created through a function decorated with `@action` or
      passed to the `action` function, this will be the module where the
      function was defined.

    This attribute enables us to retrieve the original action or function when
    recipes are executed.
    """

    origin_qualname: str
    """The fully qualified name of the action as originally defined.

    To be more precise:
    - If the action was created through a subclass of `Action`, this will be
      the fully qualified name of the subclass.
    - If the action was created through a function decorated with `@action` or
      passed to the `action` function, this will be the fully qualified name
      of the function.

    This attribute enables us to retrieve the original action or function when
    recipes are executed.
    """

    def change_to_non_retrievable(
        self, reason_why_not_retrievable: ReasonWhyNotRetrievable
    ) -> NonRetrievableActionInfo:
        """Change the action to non-retrievable.

        This happens, for example, if some changes are done to the [`Action`]
        that makes it non retrievable because some configuration values are not
        JSON serializable.

        Args:
            reason_why_not_retrievable: The reason why the action is not
                retrievable.

        Returns:
            The non-retrievable action info.
        """
        return NonRetrievableActionInfo(
            origin_type=self.origin_type,
            recipe_retrievable=False,
            reason_why_not_retrievable=reason_why_not_retrievable,
            origin_module=self.origin_module,
            origin_qualname=self.origin_qualname,
        )

    def get_retrievability_instructions(
        self, changes_as_json: str | None = None
    ) -> RetrievabilityInstructions:
        """Get the instructions to retrieve the action.

        Args:
            changes_as_json: The changes to the action as a JSON string.
                Defaults to `None`, which means no changes are needed.

        Returns:
            The retrievability instructions.
        """
        if changes_as_json is None:
            changes_as_json = "{}"

        return RetrievabilityInstructions(
            imports=self.origin_module.split("."),
            qualname=self.origin_qualname,
            changes=changes_as_json,
        )


MaybeRetrievableActionInfo = RetrievableActionInfo | NonRetrievableActionInfo
"""Type alias for a retrievable or non-retrievable action info.

We separate the two to ensure correctness for the type checker.
"""
