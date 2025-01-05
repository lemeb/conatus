"""Module for AgentState."""

from collections import Counter, OrderedDict
from typing import Literal, cast

from conatus.actions.utils.type_hint_handling import ParamType, TypeOfType
from conatus.agents.print import llm_repr
from conatus.agents.runs.config import RunConfig
from conatus.utils.common_types import ArbitraryBaseModel, JSONType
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


class AgentInstruction(ArbitraryBaseModel):
    """An instruction for the agent."""

    action_name: str
    """The name of the action to perform."""

    arguments: dict[str, JSONType]
    """The arguments for the action."""

    results: list[tuple[str, str]]
    """The results of the action, in the format (name, type_hint)."""

    def print_as_python_call(self) -> str:
        """Print the instruction as a Python call.

        Returns:
            str: The instruction as a Python call.
        """
        append = (
            "# Import the variables\n" if self.action_name == "import" else ""
        )
        results_part = (
            ", ".join(
                f"{name}: {type_hint}" for name, type_hint in self.results
            )
            if self.results
            else "_"
        )
        arguments_part = ", ".join(
            f"{name}={value}" for name, value in self.arguments.items()
        )
        return append + f"{results_part} = {self.action_name}({arguments_part})"


class AgentStateStep(ArbitraryBaseModel):
    """A step of the agent."""

    instructions: list[AgentInstruction]
    """The instructions for the step."""

    step_number: int
    """The step number."""

    def print_as_python_call(self) -> str:
        """Print the instructions as a Python call.

        Returns:
            str: The instructions as a Python call.
        """
        append = f"# Step {self.step_number}\n"
        return append + "\n".join(
            instruction.print_as_python_call()
            for instruction in self.instructions
        )


class AgentState(ArbitraryBaseModel):
    """State of the agent."""

    variables: OrderedDict[str, AgentVariable]
    """Variables."""

    vars_type_counter: Counter[str]
    """Counter of the number of variables of each type."""

    step_count: int
    """The current step number."""

    steps: OrderedDict[int, AgentStateStep]
    """The steps of the agent."""

    scratchpad: list[str]
    """The scratchpad for the agent."""

    def print_steps_as_python_call(self) -> str:
        """Print the steps as a Python call.

        Returns:
            str: The steps as a Python call.
        """
        return "\n".join(
            step.print_as_python_call() for step in self.steps.values()
        )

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
                    v_type = type(var).__name__.lower()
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
                    v_type = type(var).__name__.lower()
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

    @staticmethod
    def get_first_step(
        variables: OrderedDict[str, AgentVariable],
    ) -> AgentStateStep:
        """Get the first step.

        Args:
            variables: The variables.

        Returns:
            AgentStateStep: The first step.
        """
        instructions: list[AgentInstruction] = []
        instructions.append(
            AgentInstruction(
                action_name="import",
                arguments={},
                results=[
                    (type(var.value).__name__, var.name)
                    for var in variables.values()
                ],
            )
        )
        return AgentStateStep(instructions=instructions, step_number=0)

    @staticmethod
    def initialize_starting_variables(
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | OrderedDict[str, AgentVariable]
        | None,
        max_var_repr_len: int | None = None,
    ) -> tuple[OrderedDict[str, AgentVariable], Counter[str]]:
        """Initialize the starting variables.

        We normalize the starting variables to an OrderedDict of AgentVariables
        and a Counter of the number of variables of each type.

        If that's already the case, we just return the starting variables with
        the Counter.

        Args:
            starting_variables: The starting variables.
            max_var_repr_len: The maximum length of the string
                representation of a variable.

        Returns:
            (OrderedDict[str, AgentVariable]): The variables.
            (Counter[str]): The counter of the number of variables of each type.
        """
        if isinstance(starting_variables, OrderedDict) and all(
            isinstance(var, AgentVariable)
            for var in starting_variables.values()
        ):
            starting_variables = cast(
                "OrderedDict[str, AgentVariable]", starting_variables
            )
            variables: OrderedDict[str, AgentVariable] = starting_variables
            vars_type_counter: Counter[str] = Counter(
                str(var.type_hint) for var in variables.values()
            )

        else:
            starting_variables = cast(
                "list[ParamType] | dict[str, ParamType]", starting_variables
            )
            variables, vars_type_counter = AgentState.handle_starting_variables(
                starting_variables, max_var_repr_len
            )
        return variables, vars_type_counter

    def __init__(
        self,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | OrderedDict[str, AgentVariable]
        | None,
        *,
        config: RunConfig,
    ) -> None:
        """Initialize the AgentState.

        Args:
            starting_variables: The starting variables.
            config: The configuration of the run.
        """
        variables, vars_fallback_counter = self.normalize_starting_variables(
            starting_variables, max_var_repr_len=config.max_var_repr_len
        )
        first_step = self.get_first_step(variables)
        scratchpad: list[str] = []
        data = {
            "variables": variables,
            "vars_fallback_counter": vars_fallback_counter,
            "step_count": 0,
            "steps": OrderedDict({0: first_step}),
            "scratchpad": scratchpad,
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

    def add_result(self, result: ParamType) -> AgentVariable:
        """Add a result to the state.

        Args:
            result: The result to add.

        Returns:
            AgentVariable: The variable that was added.
        """
        type_hint = type(result).__name__.lower()
        if type_hint not in self.vars_fallback_counter:
            self.vars_fallback_counter[type_hint] = 0
        else:
            self.vars_fallback_counter[type_hint] += 1
        var_name = f"{type_hint}_{self.vars_fallback_counter[type_hint]}"
        self.variables[var_name] = AgentVariable(
            name=var_name,
            var=result,
            imported=False,
        )
        return self.variables[var_name]

    def add_instruction(
        self,
        action_name: str,
        params: dict[str, JSONType],
        rets: list[tuple[str, str]],
    ) -> None:
        """Add an instruction to the state."""
        if self.step_count not in self.steps:
            self.steps[self.step_count] = AgentStateStep(
                instructions=[], step_number=self.step_count
            )
        self.steps[self.step_count].instructions.append(
            AgentInstruction(
                action_name=action_name, arguments=params, results=rets
            )
        )

    @property
    def last_step(self) -> AgentStateStep:
        """Get the last step."""
        if self.step_count not in self.steps:
            self.steps[self.step_count] = AgentStateStep(
                instructions=[], step_number=self.step_count
            )
        return self.steps[self.step_count]
