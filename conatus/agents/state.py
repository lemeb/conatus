"""Module for AgentState."""

from collections import Counter, OrderedDict
from typing import Literal

from conatus.actions.utils.type_hint_handling import ParamType, TypeOfType
from conatus.agents.print import llm_repr
from conatus.utils.common_types import ArbitraryBaseModel
from conatus.utils.errors import InvalidStepNumberError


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
        name: str,
        var: ParamType,
        *,
        imported: bool = False,
        max_var_repr_len: int | None = None,
    ) -> None:
        """Initialize the AgentVariable."""
        data = {
            "name": name,
            "type_hint": type(var).__name__,
            "value": var,
            "imported": imported,
            "value_repr_history": [(0, llm_repr(var, max_var_repr_len))],
        }
        super().__init__(**data)


def is_castable_to_int(value: str) -> int | Literal[False]:
    """Check if a value can be cast to an int.

    Args:
        value: The value to check.

    Returns:
        int | False: The int if the value can be cast to an int, False otherwise
    """
    try:
        val = int(value)
    except (ValueError, TypeError):
        return False
    return val


class AgentState(ArbitraryBaseModel):
    """State of the agent."""

    variables: OrderedDict[str, AgentVariable]
    """Variables."""

    vars_type_counter: Counter[str]
    """Counter of the number of variables of each type."""

    @staticmethod
    def handle_starting_variables(
        starting_variables: list[ParamType] | dict[str, ParamType] | None,
        max_var_repr_len: int | None = None,
    ) -> tuple[OrderedDict[str, AgentVariable], Counter[str]]:
        """Handle the starting variables.

        Args:
            starting_variables: The starting variables.
            max_var_repr_len: The maximum length of the string
                representation of a variable.

        Returns:
            (OrderedDict[str, Variable]): The variables.
            (Counter[str]): The counter of the number of variables of each type.
        """
        variables: OrderedDict[str, AgentVariable] = OrderedDict()
        vars_type_counter: Counter[str] = Counter()
        match starting_variables:
            case None:
                return variables, vars_type_counter
            # Every variable is given a unique name based on its type and the
            # number of variables of that type that have been seen so far.
            case list():
                for var in starting_variables:
                    v_type = type(var).__name__
                    v_name = v_type + "_" + str(vars_type_counter[v_type])
                    vars_type_counter[v_type] += 1
                    variables[v_name] = AgentVariable(
                        name=v_name,
                        var=var,
                        imported=True,
                        max_var_repr_len=max_var_repr_len,
                    )
                return variables, vars_type_counter
            # If the starting variables are a dictionary, we use the keys as
            # variable names. We still use the counter to ensure homogeneity.
            case dict():  # pragma: no branch
                for v_name, var in starting_variables.items():
                    v_type = type(var).__name__
                    variables[v_name] = AgentVariable(
                        name=v_name,
                        var=var,
                        imported=True,
                        max_var_repr_len=max_var_repr_len,
                    )
                    # If the variable name is of the form <type>_<int>, we use
                    # the int as the number of variables of that type that have
                    # been seen so far. That gives us an upper bound in case
                    # we need to add more variables of that type.
                    if (
                        len(sp := v_name.split("_")) > 1
                        and (i := is_castable_to_int(sp[1]))
                        and i > vars_type_counter[sp[0]]
                    ):
                        vars_type_counter[sp[0]] = i
                return variables, vars_type_counter

    def __init__(
        self,
        starting_variables: list[ParamType] | dict[str, ParamType] | None,
        *,
        max_var_repr_len: int | None = None,
    ) -> None:
        """Initialize the AgentState."""
        variables, vars_type_counter = self.handle_starting_variables(
            starting_variables, max_var_repr_len
        )
        data = {
            "variables": variables,
            "vars_type_counter": vars_type_counter,
        }
        super().__init__(**data)

    def repr_at_step(self, var_name: str, step: int) -> str:
        """Get the repr of the value of the variable at a given step.

        Args:
            var_name: The name of the variable.
            step: The step number.

        Returns:
            str: The repr of the value of the variable at the given step.
        """
        return self.variables[var_name].repr_at_step(step)
