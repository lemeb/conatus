"""Variables in the runtime."""

from abc import abstractmethod
from typing import Protocol, runtime_checkable

from conatus._types import ParamType, TypeOfType
from conatus.utils.common_types import ArbitraryBaseModel
from conatus.utils.errors import InvalidStepNumberError

DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE = 300


@runtime_checkable
class LLMReprProvider(Protocol):
    """Protocol for an LLM repr provider."""

    @abstractmethod
    def llm_repr(self) -> str:
        """Get the repr of the variable for the LLM."""
        ...  # pragma: no cover


def llm_repr(var: ParamType, max_var_repr_len: int | None = None) -> str:
    """Get the repr of the variable for the LLM.

    If the variable has a llm_repr method, we use that. Otherwise, we
    fallback to the default repr.

    Args:
        var: The variable to get the repr of.
        max_var_repr_len: The maximum length of the repr of the variable.

    Returns:
        str: The repr of the variable.
    """
    if max_var_repr_len is None:
        max_var_repr_len = DEFAULT_MAX_STR_REPR_LEN_PER_VARIABLE
    if isinstance(var, LLMReprProvider):
        return var.llm_repr()
    if len(repr(var)) <= max_var_repr_len:
        return repr(var)
    return (
        f"{repr(var)[:max_var_repr_len]}... "
        f"(truncated after {max_var_repr_len} characters)"
    )


class AgentVariable(ArbitraryBaseModel):
    """Variable for Agents."""

    name: str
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

    def __init__(
        self,
        name: str,
        value: ParamType,
        *,
        imported: bool = False,
        max_var_repr_len: int | None = None,
    ) -> None:
        """Initialize the AgentVariable."""
        data = {
            "name": name,
            "type_hint": type(value).__name__,
            "value": value,
            "imported": imported,
            "value_repr_history": [(0, llm_repr(value, max_var_repr_len))],
        }
        super().__init__(**data)

    def update(self, value: ParamType, step: int) -> None:
        """Update the value of the variable.

        Args:
            value: The new value of the variable.
            step: The step number.
        """
        self.value = value
        self.value_repr_history.append((step, llm_repr(value)))

    @staticmethod
    def _convert_type_str_to_potential_var_name(
        type_str: str,
    ) -> str:
        """Convert a type string to a potential variable name.

        This is very much a belts-and-suspenders safety net in case one of
        the type identifiers contain something like a '[', but it's not
        clear that it's necessary in practice.

        Args:
            type_str: The type string.

        Returns:
            str: The potential variable name.
        """
        clean_type_str = ""
        for letter in type_str:
            if letter.isidentifier():
                clean_type_str += letter
            else:
                clean_type_str += "_"
        return clean_type_str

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
