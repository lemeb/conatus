"""The `RawAction` type alias."""

# pyright: reportImportCycles=false

from __future__ import annotations

from typing import TYPE_CHECKING, TypeAlias

if TYPE_CHECKING:
    from conatus.actions.action import Action, ActionBlueprint
    from conatus.actions.starter_packs import ActionStarterPack
    from conatus_common._types import FunctionType

RawAction: TypeAlias = (
    "Action | ActionBlueprint | ActionStarterPack | FunctionType"
)
"""A raw action that can be converted to an action.

Can be either:

- An instance of [`Action`][conatus.actions.action.Action]
- An instance of [`ActionBlueprint`][conatus.actions.action.ActionBlueprint]
- An instance of [`ActionStarterPack`
  ][conatus.actions.starter_packs.ActionStarterPack]
- A function, as defined by the [`FunctionType`
  ][conatus_common._types.FunctionType] type.
"""
