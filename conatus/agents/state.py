"""Module for AgentState."""

from collections import Counter, OrderedDict
from typing import Literal, cast, overload

from conatus.actions.utils.type_hint_handling import ParamType, TypeOfType
from conatus.agents.config import RunConfig
from conatus.agents.print import llm_repr
from conatus.agents.types_ import ExpectedInputType
from conatus.utils.common_processing import check_name_is_not_reserved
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

    vars_fallback_counter: Counter[str]
    """Counter of the number of variables with fallback type names.

    If the name of a variable is not provided, we automatically generate a
    name of the format `<type>_<int>`, where `<type>` is the type of the
    variable and `<int>` is the number of variables of that type that have
    had that name format. If a variable of `<type>` is given a name, we
    **do not** increment the number.

    We also try to handle variables of that format that were given by the user:
    if the user provides a variable of the form `<type>_<int>`, we update the
    counter so that `<type>` is at least `<int> + 1`. This means that we might
    start a run where the counter has a value for `<type>` that is higher than
    the number of variables of that type that have been seen so far. This is
    a little funny-looking, but it's safer that way.
    """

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
    def update_vars_fallback_counter(
        variables: OrderedDict[str, AgentVariable]
        | OrderedDict[str, TypeOfType]
        | OrderedDict[str, ParamType],
        vars_fallback_counter: Counter[str] | None = None,
    ) -> Counter[str]:
        """Update the vars_fallback_counter.

        We take either a predefined counter or an empty one, and update it with
        the variables that are given.

        See [`vars_fallback_counter`
        ][conatus.agents.state.AgentState.vars_fallback_counter] for more
        information.

        Args:
            variables: The variables. We don't really care about the types of
                the values in the dictionary, since we only care about the keys.
            vars_fallback_counter: The vars fallback counter.

        Returns:
            (Counter[str]): The updated counter.
        """
        if vars_fallback_counter is None:
            vars_fallback_counter = Counter()
        for v_name in variables:
            if (
                len(sp := v_name.split("_")) > 1
                and (i := is_castable_to_int(sp[1]))
                and i > vars_fallback_counter[sp[0]]
            ):
                vars_fallback_counter[sp[0]] = i
        return vars_fallback_counter

    @overload
    @staticmethod
    def normalize_in_or_outputs_list(
        *,
        in_or_outputs: list[TypeOfType],
        kind_of_in_outputs: Literal["output_types"],
        max_var_repr_len: int | None,
        normalized_values: OrderedDict[str, TypeOfType],
        vars_fallback_counter: Counter[str],
    ) -> tuple[OrderedDict[str, TypeOfType], Counter[str]]: ...

    @overload
    @staticmethod
    def normalize_in_or_outputs_list(
        *,
        in_or_outputs: list[TypeOfType],
        kind_of_in_outputs: Literal["input_types"],
        max_var_repr_len: int | None,
        normalized_values: OrderedDict[str, TypeOfType],
        vars_fallback_counter: Counter[str],
    ) -> tuple[OrderedDict[str, TypeOfType], Counter[str]]: ...

    @overload
    @staticmethod
    def normalize_in_or_outputs_list(
        *,
        in_or_outputs: list[ParamType],
        kind_of_in_outputs: Literal["starting_variables"],
        max_var_repr_len: int | None,
        normalized_values: OrderedDict[str, AgentVariable],
        vars_fallback_counter: Counter[str],
    ) -> tuple[OrderedDict[str, AgentVariable], Counter[str]]: ...

    @staticmethod
    def normalize_in_or_outputs_list(
        *,
        in_or_outputs: list[TypeOfType] | list[ParamType],
        kind_of_in_outputs: Literal[
            "input_types", "output_types", "starting_variables"
        ],
        max_var_repr_len: int | None,
        normalized_values: OrderedDict[str, TypeOfType]
        | OrderedDict[str, AgentVariable],
        vars_fallback_counter: Counter[str],
    ) -> tuple[
        OrderedDict[str, TypeOfType] | OrderedDict[str, AgentVariable],
        Counter[str],
    ]:
        """Normalize a list of starting variables.

        Args:
            in_or_outputs: The list of starting variables.
            kind_of_in_outputs: The kind of `in_or_outputs`. This should be one
                of "input_types", "output_types", or "starting_variables".
            max_var_repr_len: The maximum length of the string
            normalized_values: The normalized values.
            vars_fallback_counter: The counter of the number of variables of
                each type.

        Returns:
            (OrderedDict[str, TypeOfType]): The starting variables, now in an
                OrderedDict.
            (Counter[str]): The counter of the number of variables of each type.
        """
        for var in in_or_outputs:
            # Get the key for the variable
            v_type = AgentVariable._convert_type_str_to_potential_var_name(  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
                type(cast("ParamType", var)).__name__.lower()
                if kind_of_in_outputs == "starting_variables"
                else getattr(var, "__name__", "input").lower()
            )
            v_name = v_type + "_" + str(vars_fallback_counter[v_type])
            vars_fallback_counter[v_type] += 1

            if kind_of_in_outputs == "starting_variables":
                normalized_values[v_name] = AgentVariable(
                    name=v_name,
                    var=cast("ParamType", var),
                    imported=True,
                    max_var_repr_len=max_var_repr_len,
                )
            else:
                normalized_values = cast(
                    "OrderedDict[str, TypeOfType]", normalized_values
                )
                normalized_values[v_name] = var
        return normalized_values, vars_fallback_counter

    @overload
    @staticmethod
    def process_unstructured_inputs_or_outputs(
        in_or_outputs: list[TypeOfType]
        | dict[str, TypeOfType]
        | TypeOfType
        | None,
        kind_of_in_outputs: Literal["input_types"],
        max_var_repr_len: int | None = None,
    ) -> tuple[
        OrderedDict[str, TypeOfType], Counter[str], ExpectedInputType
    ]: ...

    @overload
    @staticmethod
    def process_unstructured_inputs_or_outputs(
        in_or_outputs: list[TypeOfType]
        | dict[str, TypeOfType]
        | TypeOfType
        | None,
        kind_of_in_outputs: Literal["output_types"],
        max_var_repr_len: int | None = None,
    ) -> tuple[
        OrderedDict[str, TypeOfType], Counter[str], ExpectedInputType
    ]: ...

    @overload
    @staticmethod
    def process_unstructured_inputs_or_outputs(
        in_or_outputs: list[ParamType] | dict[str, ParamType] | None,
        kind_of_in_outputs: Literal["starting_variables"],
        max_var_repr_len: int | None = None,
    ) -> tuple[
        OrderedDict[str, AgentVariable], Counter[str], ExpectedInputType
    ]: ...

    @staticmethod
    def process_unstructured_inputs_or_outputs(
        in_or_outputs: list[TypeOfType]
        | dict[str, TypeOfType]
        | TypeOfType
        | list[ParamType]
        | dict[str, ParamType]
        | None,
        kind_of_in_outputs: Literal[
            "input_types", "output_types", "starting_variables"
        ],
        max_var_repr_len: int | None = None,
    ) -> tuple[
        OrderedDict[str, AgentVariable] | OrderedDict[str, TypeOfType],
        Counter[str],
        ExpectedInputType,
    ]:
        """Process unstructured inputs or outputs to an OrderedDict.

        This function is meant to be common to all three kinds of inputs or
        outputs: `input_types`, `output_types`, and `starting_variables`:

            - `input_types`: We pass the user input for the `inputs` fields,
              which is meant to be a singleton, list or dictionary of
              TypeOfTypes. We return an OrderedDict of TypeOfTypes. That dict
              either keeps the keys of the input dictionary, or generates new
              keys based on the type of the variables.
            - `output_types`: We pass the user input for the `outputs` fields,
              and perform the same operations as for `input_types`.
            - `starting_variables`: We pass the user input for the
               `starting_variables` field, which can be a singleton, list or
               dictionary of ParamTypes. We return an OrderedDict of
               AgentVariables. That dict either keeps the keys of the input
               dictionary, or generates new keys based on the type of the
               variables.

        Args:
            in_or_outputs: The input types, output types, or starting variables.
                If the kind_of_in_outputs is "starting_variables", this should
                be a list or dictionary of ParamTypes. We don't accept a single
                ParamType because we can't tell if it's a list or a dictionary,
                and this could lead to confusion. If the kind_of_in_outputs is
                "input_types" or "output_types", this should be a list or
                dictionary of TypeOfTypes, or a single TypeOfType.
            kind_of_in_outputs: The kind of `in_or_outputs`. This should be one
                of "input_types", "output_types", or "starting_variables".
            max_var_repr_len: The maximum length of the string
                representation of a variable.

        Returns:
            (OrderedDict[str, AgentVariable] | OrderedDict[str, TypeOfType]):
                If the kind_of_in_outputs is "starting_variables", we return an
                OrderedDict of AgentVariables. Otherwise, we return an
                OrderedDict of TypeOfTypes.
            (Counter[str]): The counter of the number of variables of each type.
            (ExpectedInputType): The type of the starting variables, as a string
                indicating whether they were a list, a dictionary, or None.
        """
        normalized_values: (
            OrderedDict[str, TypeOfType] | OrderedDict[str, AgentVariable]
        ) = OrderedDict()
        vars_fallback_counter: Counter[str] = Counter()

        match in_or_outputs:
            case None:
                return normalized_values, vars_fallback_counter, "none"

            # Every variable is given a unique name based on its type and the
            # number of variables of that type that have been seen so far.
            case list():
                for var in in_or_outputs:  # pyright: ignore[reportUnknownVariableType]
                    var = cast("TypeOfType | ParamType", var)
                    # Get the key for the variable
                    v_type = (
                        AgentVariable._convert_type_str_to_potential_var_name(  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
                            type(cast("ParamType", var)).__name__.lower()
                            if kind_of_in_outputs == "starting_variables"
                            else getattr(var, "__name__", "input").lower()
                        )
                    )
                    v_name = v_type + "_" + str(vars_fallback_counter[v_type])
                    if kind_of_in_outputs == "output_types":
                        v_name = "output_" + v_name
                    vars_fallback_counter[v_type] += 1

                    if kind_of_in_outputs == "starting_variables":
                        normalized_values[v_name] = AgentVariable(
                            name=v_name,
                            var=cast("ParamType", var),
                            imported=True,
                            max_var_repr_len=max_var_repr_len,
                        )
                    else:
                        normalized_values[v_name] = cast("TypeOfType", var)  # type: ignore[assignment]
                return normalized_values, vars_fallback_counter, "list"

            # If the starting variables are a dictionary, we use the keys as
            # variable names. We still use the counter to ensure homogeneity.
            case dict():  # pragma: no branch
                for v_name, var in in_or_outputs.items():  # pyright: ignore[reportUnknownVariableType]
                    v_name = cast("str", v_name)  # type: ignore[redundant-cast]
                    check_name_is_not_reserved(v_name, kind="variable")

                    var = cast("TypeOfType | ParamType", var)
                    v_type = (
                        AgentVariable._convert_type_str_to_potential_var_name(  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
                            type(cast("ParamType", var)).__name__.lower()
                            if kind_of_in_outputs == "starting_variables"
                            else getattr(var, "__name__", "input").lower()
                        )
                    )
                    if kind_of_in_outputs == "starting_variables":
                        normalized_values[v_name] = AgentVariable(
                            name=v_name,
                            var=var,
                            imported=True,
                            max_var_repr_len=max_var_repr_len,
                        )
                    else:
                        normalized_values[v_name] = cast("TypeOfType", var)  # type: ignore[assignment]

                vars_fallback_counter = AgentState.update_vars_fallback_counter(
                    normalized_values, vars_fallback_counter
                )
                return normalized_values, vars_fallback_counter, "dict"

            case _:
                # Just convert to a list and call the list case
                normalized_values, vars_fallback_counter, _ = (
                    AgentState.process_unstructured_inputs_or_outputs(
                        in_or_outputs=[in_or_outputs],
                        kind_of_in_outputs=kind_of_in_outputs,
                        max_var_repr_len=max_var_repr_len,
                    )
                )
                return normalized_values, vars_fallback_counter, "singleton"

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
    def normalize_starting_variables(
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | OrderedDict[str, AgentVariable]
        | None,
        *,
        max_var_repr_len: int | None = None,
        vars_fallback_counter: Counter[str] | None = None,
    ) -> tuple[OrderedDict[str, AgentVariable], Counter[str]]:
        """Initialize and normalize the starting variables.

        We normalize the starting variables to an OrderedDict of AgentVariables
        and a Counter of the number of variables of each type.

        If that's already the case, we just return the starting variables with
        the Counter.

        Args:
            starting_variables: The starting variables.
            max_var_repr_len: The maximum length of the string
                representation of a variable.
            vars_fallback_counter: The counter of the number of variables of
                each type.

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
            vars_fallback_counter = AgentState.update_vars_fallback_counter(
                variables, vars_fallback_counter
            )
        else:
            starting_variables = cast(
                "list[ParamType] | dict[str, ParamType]", starting_variables
            )
            variables, vars_fallback_counter, _ = (
                AgentState.process_unstructured_inputs_or_outputs(
                    in_or_outputs=starting_variables,
                    kind_of_in_outputs="starting_variables",
                    max_var_repr_len=max_var_repr_len,
                )
            )
        return variables, vars_fallback_counter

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
