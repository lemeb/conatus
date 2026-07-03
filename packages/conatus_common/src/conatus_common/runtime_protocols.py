"""Structural Protocols for runtime objects consumed outside `runtime`.

This module is a deliberate *leaf*: it must not import from
`conatus_core.runtime` (which would re-introduce the very import cycle these
Protocols exist to break). It defines the **minimal** structural surface of
[`RuntimeVariable`][conatus_core.runtime.variable.RuntimeVariable] and
[`RuntimeState`][conatus_core.runtime.state.RuntimeState] that the `models` and
`actions` packages actually touch, so those packages can depend on a thin
typing contract instead of the concrete (heavier) runtime classes.

Only members read or called by consumers are declared:

* `RuntimeVariable`: `name`, plus `value` / `update` reached
  transitively through `RuntimeState.variables` in `actions.action`.
* `RuntimeState`: `variables`, `step_count`,
  `termination_sentinel`, `pending_variable_updates` and
  `add_result`.

No consumer performs an `isinstance` check against either symbol, so the
Protocols are intentionally **not** `@runtime_checkable`.

**The boundary rule.** `models` and `actions` are the *Protocol world*: they
must not import `conatus_core.runtime`, so they type runtime objects with these
Protocols. `agents` and `runtime` are the *concrete world*: they depend on
`conatus_core.runtime` directly and use the concrete classes. A value crosses
from one world to the other only at an `agents`-layer seam, where it is narrowed
with an explicit `cast` — see
[`ComputerUseAIInterface.make_first_prompt`
][conatus_core.agents.ai_interfaces.computer_use.ComputerUseAIInterface.make_first_prompt],
which casts a Protocol-typed `variables_to_hide` back to the concrete
`list[RuntimeVariable]` the concrete-typed renderer expects. That cast is sound
because the values provably originate from `Runtime.variables`; structural
typing simply can't prove it, so the boundary is where the proof is asserted by
hand. Full rationale: `docs/internals/runtime_protocols.md`.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Mapping, MutableSequence

    from conatus_common._types import ParamType


class RuntimeVariable(Protocol):
    """Structural view of a runtime variable.

    Captures only the members consumers read: the `name` attribute (read
    by [`CUAction.arguments_as_dict`
    ][conatus_llm.inputs_outputs.tool_calls.CUAction.arguments_as_dict] and
    by [`Action.force_variable_update`
    ][toolforge.action.Action.force_variable_update]) plus `value` and
    `update`, which are reached through [`variables`
    ][conatus_common.runtime_protocols.RuntimeState.variables] during variable
    reconciliation.
    """

    name: str
    """The name of the variable."""

    value: ParamType
    """The current value of the variable."""

    def update(
        self,
        value: ParamType,
        step: int,
        *,
        skip_if_equal: bool = False,
        max_var_repr_len: int | None = None,
    ) -> bool:
        """Update the variable's value and record it in history.

        Args:
            value: The new value of the variable.
            step: The step number at which the update occurs.
            skip_if_equal: Whether to skip the update when the new
                representation matches the current one.
            max_var_repr_len: Optional maximum length for the value's
                representation.

        Returns:
            Whether the variable was updated.
        """
        ...


class RuntimeState(Protocol):
    """Structural view of the runtime state.

    Captures only the members touched by consumers in `actions`: the
    `variables` mapping, the `step_count` counter, the
    `termination_sentinel` flag (written by
    `actions.preloaded.standard_actions`), the
    `pending_variable_updates` buffer and the `add_result` method.
    """

    @property
    def variables(self) -> Mapping[str, RuntimeVariable]:
        """Mapping of variable names to their runtime variables."""
        ...

    step_count: int
    """The current step number."""

    termination_sentinel: bool
    """Whether the runtime has been asked to terminate."""

    @property
    def pending_variable_updates(self) -> MutableSequence[str]:
        """Buffer of variable names modified by the latest instruction."""
        ...

    def add_result(
        self,
        result: ParamType,
        variable_name: str | None = None,
        *,
        imported: bool = False,
    ) -> RuntimeVariable:
        """Store a result in the state, creating or updating a variable.

        Args:
            result: The value to store.
            variable_name: Optional name for the variable; generated when
                omitted.
            imported: Whether the variable was imported at runtime start.

        Returns:
            The variable that was created or updated.
        """
        ...
