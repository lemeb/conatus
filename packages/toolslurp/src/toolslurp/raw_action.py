"""The `RawAction` type alias."""

# pyright: reportImportCycles=false

from __future__ import annotations

from typing import TYPE_CHECKING, TypeAlias

if TYPE_CHECKING:
    from conatus_common._types import FunctionType

    from toolslurp.action import Action, ActionBlueprint
    from toolslurp.starter_packs import ActionStarterPack

RawAction: TypeAlias = (
    "Action | ActionBlueprint | ActionStarterPack | FunctionType"
)
"""A raw action that can be converted to an action.

Can be either:

- An instance of [`Action`][toolslurp.action.Action]
- An instance of [`ActionBlueprint`][toolslurp.action.ActionBlueprint]
- An instance of [`ActionStarterPack`
  ][toolslurp.starter_packs.ActionStarterPack]
- A function, as defined by the [`FunctionType`
  ][conatus_common._types.FunctionType] type.
"""
