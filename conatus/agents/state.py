"""Module for AgentState."""

from conatus.actions.utils.type_hint_handling import ParamType, TypeOfType
from conatus.agents.print import llm_repr
from conatus.utils.common_types import ArbitraryBaseModel
from conatus.utils.errors import InvalidStepNumberError


class AgentVariable(ArbitraryBaseModel):
    """Variable for Agents."""

    type_hint: TypeOfType
    value: ParamType
    imported: bool

    value_repr_history: list[tuple[int, str]]
    """Tuple of all of the values the variable has taken on.

    To avoid memory issues, we only track the changes in the value of the
    variable. This means that the value_repr_history is of the form
    [(step_number, value_repr), ...]. To find the value of the variable at a
    given step, we can use the value_at_step method.
    """

    def repr_at_step(self, step: int) -> str:
        """Get the repr of the value of the variable at a given step.

        Args:
            step: The step number. Use -1 to get the latest value.

        Returns:
            str: The repr of the value of the variable at the given step.

        Raises:
            InvalidStepNumberError: If the step number is invalid, either
                because it is negative or because it is lower than the first
                step number in the value_repr_history.
        """
        # Start at the end of the list and work backwards until we find a step
        # number that is less than or equal to the given step.
        if step == -1:
            return self.value_repr
        if step < 0:
            msg = "Step number must be 0 or more, or -1 for the latest value."
            raise InvalidStepNumberError(msg)
        for step_number, value_repr in reversed(self.value_repr_history):
            if step_number <= step:
                return value_repr
        msg = f"The variable was not yet defined at step {step}."
        msg += "Variable history: \n"
        msg += str(self.value_repr_history)
        raise InvalidStepNumberError(msg)

    @property
    def value_repr(self) -> str:
        """Get the repr of the value of the variable."""
        return self.value_repr_history[-1][1]

    def __init__(
        self,
        var: ParamType,
        *,
        imported: bool = False,
        max_var_repr_len: int | None = None,
    ) -> None:
        """Initialize the AgentVariable."""
        data = {
            "type_hint": type(var).__name__,
            "value": var,
            "imported": imported,
            "value_repr_history": [(0, llm_repr(var, max_var_repr_len))],
        }
        super().__init__(**data)
