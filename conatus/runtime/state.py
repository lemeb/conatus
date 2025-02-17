"""Module for RuntimeState."""

import sys
from abc import ABC, abstractmethod
from collections import Counter, OrderedDict
from dataclasses import dataclass
from typing import (
    Literal,
    cast,
    overload,
)

from conatus._types import (
    ExpectedTaskInputType,
    ParamType,
    TypeOfType,
)
from conatus.actions.utils.type_hint_handling import process_typehint
from conatus.runtime.variable import RuntimeVariable
from conatus.tasks.config import (
    ConsolidatedTaskConfig,
)
from conatus.utils.common_processing import (
    check_name_is_not_reserved,
    generate_import_statement,
)
from conatus.utils.common_types import JSONType

if sys.version_info >= (3, 11):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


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


class RuntimeInstruction(ABC):
    """Instruction for the [`Runtime`][conatus.runtime.runtime.Runtime].

    There are two types of instructions that are executable by the [`Runtime`
    ][conatus.runtime.runtime.Runtime]:

    * [`RuntimeJSONInstruction`][conatus.runtime.state.RuntimeJSONInstruction],
    which are structured instructions that are sent through the function
    calling capabilities of an AI model.
    * [`RuntimePythonInstruction`
      ][conatus.runtime.state.RuntimePythonInstruction],
      which is essentially a piece of Python code.

    Each of these classes has a `code` method, which returns the code of the
    instruction. This will be essentially for replaying the run.

    !!! note "No execution capabilities"

        This class, and its subclasses, do not have any execution capabilities.
        The actual execution is done by the [`Runtime`
        ][conatus.runtime.runtime.Runtime] class. Treat this class as a piece
        of code.

        We're doing this in large part to avoid circular imports. See the
        documentation of [`RuntimeState`][conatus.runtime.state.RuntimeState]
        for more information.
    """

    @abstractmethod
    def code(self) -> str:
        """Get the code of the instruction."""

    @abstractmethod
    def import_statements(self) -> list[tuple[str, str]]:
        """Get the import statements for the instruction.

        The import statements are returned as a list of tuples, where the
        first element is the module name and the second element is the name of
        the object.

        Returns:
            list[tuple[str, str]]: The import statements for the instruction.
        """


@dataclass
class RuntimeJSONInstruction(RuntimeInstruction):
    """An instruction for the agent that is a JSON call.

    ```python
    from conatus.runtime.state import RuntimeJSONInstruction

    instruction = RuntimeJSONInstruction(
        action_name="search_google",
        arguments={"query": "What happens if you eat soap?"},
        results=[("result", str)],
    )
    assert instruction.code() == (
        "result: str = search_google(query='What happens if you eat soap?')"
    )
    ```
    """

    action_name: str
    """The name of the action to perform."""

    arguments: dict[str, JSONType | RuntimeVariable]
    """The arguments for the action.

    The arguments can be either a [`JSONType`][conatus.runtime.state.JSONType]
    or a [`RuntimeVariable`][conatus.runtime.state.RuntimeVariable].
    """

    results: list[tuple[str, TypeOfType]]
    """The results of the action, in the format (name, type_hint)."""

    @override
    def code(self) -> str:
        """Get the Python code of the instruction.

        Returns:
            str: The Python code of the instruction.
        """
        results_part: str
        type_hint_str: str
        if not self.results:
            results_part = "_"
        elif len(self.results) == 1:
            type_hint_str = process_typehint(
                self.results[0][1], return_type="str", allow_qualnames=False
            )
            results_part = f"{self.results[0][0]}: {type_hint_str}"
        else:
            results_part = ""
            for name, type_hint in self.results:
                type_hint_str = process_typehint(
                    type_hint, return_type="str", allow_qualnames=False
                )
                results_part += f"{name}: {type_hint_str}\n"
            results_part = results_part.rstrip("\n")
            results_part += "\n"
            results_part += ", ".join(f"{name}" for name, _ in self.results)

        def argument_to_str(argument: JSONType | RuntimeVariable) -> str:
            if isinstance(argument, RuntimeVariable):
                return argument.name
            if isinstance(argument, str):
                return repr(argument)
            return str(argument)

        arguments_part = ", ".join(
            argument_to_str(value)
            if name == "_"
            else f"{name}={argument_to_str(value)}"
            for name, value in self.arguments.items()
        )
        return f"{results_part} = {self.action_name}({arguments_part})"

    @override
    def import_statements(self) -> list[tuple[str, str]]:
        """Get the import statements for the instruction.

        Returns:
            list[tuple[str, str]]: The import statements for the instruction.
        """
        all_types: set[type] = set()
        for _, type_hint in self.results:
            type_hint_set: set[type | str] = process_typehint(
                type_hint, return_type="set"
            )
            for type_or_str in type_hint_set:
                if isinstance(type_or_str, type):
                    all_types.add(type_or_str)
        import_statements_type_hints: list[tuple[str, str] | None] = [
            generate_import_statement(type_hint) for type_hint in all_types
        ]
        return [
            import_statement
            for import_statement in import_statements_type_hints
            if import_statement is not None
        ]


class RuntimePythonInstruction(RuntimeInstruction):
    """An instruction for the agent that is a Python code snippet.

    ```python
    from conatus.runtime.state import RuntimePythonInstruction

    code_snippet = "result = 10093/100"
    instruction = RuntimePythonInstruction(code_snippet)
    assert instruction.code() == code_snippet
    ```
    """

    snippet: str
    """The Python code of the instruction."""

    @override
    def code(self) -> str:
        """Get the Python code of the instruction.

        It's just the snippet.

        Returns:
            str: The instruction as Python code.
        """
        return self.snippet

    @override
    def import_statements(self) -> list[tuple[str, str]]:
        """Get the import statements for the instruction.

        Returns:
            list[tuple[str, str]]: The import statements for the instruction.
        """
        # NOTE: For now, we don't have a way to extract import statements from
        # a Python snippet. This might be added in the future.
        return []

    def __init__(self, snippet: str) -> None:
        """Initialize the instruction."""
        self.snippet = snippet


@dataclass
class RuntimeStateStep:
    """Step taken by the agent.

    During the lifecycle of an [agent run
    ][conatus.agents.runs.base.BaseAgentRun],
    the agent can take multiple steps. We tend to think of each step as a
    single action taken by the agent, but this is not the case: a single step
    can contain multiple instructions. AI providers, in particular, offer
    parallel tool calling, which allows for multiple instructions to be
    executed in a single step.
    """

    instructions: list[RuntimeJSONInstruction | RuntimePythonInstruction]
    """The instructions for the step."""

    step_number: int
    """The step number."""

    def code(self) -> str:
        """Get the code of the instructions.

        Returns:
            str: The code of the instructions.
        """
        if self.step_number == 0:
            append = (
                "# Step 0\n"
                if len(self.instructions) > 0
                else "# Step 0 -- No variables imported\n"
            )
        else:
            append = f"# Step {self.step_number}\n"
        return append + "\n".join(
            instruction.code() for instruction in self.instructions
        )

    def import_statements(self) -> list[tuple[str, str]]:
        """Get the import statements for the instructions.

        Returns:
            list[tuple[str, str]]: The import statements for the instructions.
        """
        all_imports: list[tuple[str, str]] = []
        for instruction in self.instructions:
            all_imports.extend(instruction.import_statements())
        return all_imports


@dataclass
class RuntimeState:
    """State of the the agent's [`Runtime`][conatus.runtime.runtime.Runtime].

    At its most basic level, this class essentially stores two things:

    1. A dictionary of the currently available variables. Each variable is
       a [`RuntimeVariable`
       ][conatus.runtime.variable.RuntimeVariable] object,
       which acts as a wrapper around the real thing.
    2. Every step that has been executed. Each step is a
       [`RuntimeStateStep`][conatus.runtime.state.RuntimeStateStep] object,
       which contains a list of
       [`RuntimeInstruction`][conatus.runtime.instruction.RuntimeInstruction]
       objects. [^1] Note that instructions and steps are two different things,
       since we can execute multiple instructions in a single step.

    [^1]: Technically, the type hint is a list of either
    [`RuntimeJSONInstruction`
    ][conatus.runtime.instruction.RuntimeJSONInstruction] or
    [`RuntimePythonInstruction`
    ][conatus.runtime.instruction.RuntimePythonInstruction], because some of the
    attributes shared by both of these subclasses (e.g. `stdout_output`) have
    default values and cannot be expressed in the [`RuntimeInstruction`
    ][conatus.runtime.instruction.RuntimeInstruction] superclass.

    !!! note "[`Action`][conatus.actions.Action]s are not stored in the state"

        [`RuntimeState`][conatus.runtime.state.RuntimeState] does not
        keep track of [`Action`][conatus.actions.Action]s. This has to do with
        avoiding circular imports.

        [`Action`][conatus.actions.Action]s need to be able to access the
        [`RuntimeState`][conatus.runtime.state.RuntimeState] if they
        want to modify it. This means that we can't import [`Action`
        ][conatus.actions.Action] in this module.

        Therefore, [`RuntimeState`][conatus.runtime.state.RuntimeState]
        is a class that exists independently of the [`Runtime`
        ][conatus.runtime.runtime.Runtime], which needs access to
        [`Action`][conatus.actions.Action]s to use them.

    # Handling starting and unnamed variables

    This class also contains a significant amount of machinery to handle
    variables that are given by the user. The
    [`process_unstructured_inputs_or_outputs`
    ][conatus.runtime.state.RuntimeState.process_unstructured_inputs_or_outputs]
    method is key to this.

    The general idea is that the user is free to provide inputs with or without
    names. In the latter case, we generate names for the variables according to
    the type of the variable.

    For instance, if the user provides two integers as an input, they will be
    named `int_0` and `int_1`. We also keep track of these variable names, in
    case we need to create more variables without having explicit names
    attached to them.

    The tracking of this scheme is done with the [`vars_fallback_counter`
    ][conatus.runtime.state.RuntimeState.vars_fallback_counter] attribute
    """

    variables: OrderedDict[str, RuntimeVariable]
    """A dictionary of the variables in the state."""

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

    steps: OrderedDict[int, RuntimeStateStep]
    """The steps of the agent."""

    def import_statements_as_code(self) -> str:
        """Get the import statements as a Python call.

        Returns:
            str: The import statements as a Python call.
        """
        all_imports: dict[str, set[str]] = {}
        for step in self.steps.values():
            for module, name in step.import_statements():
                if module not in all_imports:
                    all_imports[module] = set()
                all_imports[module].add(name)
        return "\n".join(
            f"from {module} import {', '.join(names)}"
            for module, names in all_imports.items()
        )

    def code(self) -> str:
        """Print the steps as a Python call.

        Returns:
            str: The steps as a Python call.
        """
        imports_code = self.import_statements_as_code()
        imports_code_str = imports_code + "\n" if imports_code else ""
        return imports_code_str + "\n".join(
            step.code() for step in self.steps.values()
        )

    @staticmethod
    def update_vars_fallback_counter(
        variables: OrderedDict[str, RuntimeVariable]
        | OrderedDict[str, TypeOfType]
        | OrderedDict[str, ParamType],
        vars_fallback_counter: Counter[str] | None = None,
    ) -> Counter[str]:
        """Update the vars_fallback_counter.

        We take either a predefined counter or an empty one, and update it with
        the variables that are given.

        See [`vars_fallback_counter`
        ][conatus.runtime.state.RuntimeState.vars_fallback_counter] for
        more information.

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

    @staticmethod
    def _get_variable_type(
        var: TypeOfType | ParamType,
        kind_of_in_outputs: Literal[
            "input_types", "output_types", "starting_variables"
        ],
    ) -> str:
        """Get the variable type string based on the input variable and kind.

        Args:
            var: The input type or parameter.
            kind_of_in_outputs: The kind of input/output.

        Returns:
            (str): The processed type string.
        """
        type_str = (
            type(cast("ParamType", var)).__name__.lower()
            if kind_of_in_outputs == "starting_variables"
            else getattr(var, "__name__", "input").lower()
        )
        return (
            RuntimeVariable._convert_type_str_to_potential_var_name(type_str)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
        )

    @staticmethod
    def _process_none() -> (
        tuple[
            OrderedDict[str, TypeOfType] | OrderedDict[str, RuntimeVariable],
            Counter[str],
            ExpectedTaskInputType,
        ]
    ):
        """Process when the input is None.

        Returns:
            (OrderedDict): An empty ordered dict.
            (Counter): An empty counter.
            (ExpectedTaskInputType): The string "none".
        """
        normalized_values: OrderedDict[str, TypeOfType] = OrderedDict()
        vars_fallback_counter: Counter[str] = Counter()
        return normalized_values, vars_fallback_counter, "none"

    @staticmethod
    def _process_list(
        *,
        in_or_outputs: list[TypeOfType] | list[ParamType],
        kind_of_in_outputs: Literal[
            "input_types", "output_types", "starting_variables"
        ],
        max_var_repr_len: int | None,
        expected_input_types: OrderedDict[str, TypeOfType] | None = None,
    ) -> tuple[
        OrderedDict[str, TypeOfType] | OrderedDict[str, RuntimeVariable],
        Counter[str],
        ExpectedTaskInputType,
    ]:
        """Process a list of inputs or outputs.

        Args:
            in_or_outputs: A list of types or parameters.
            kind_of_in_outputs: The kind of inputs/outputs.
            max_var_repr_len: Maximum length for a variable's repr.
            expected_input_types: The expected input types, as a list of
                variable names and their types. If
                kind_of_in_outputs is "starting_variables", we will use this
                list to compare the types of the starting variables with the
                expected input types.

        Returns:
            (OrderedDict): Normalized values with generated keys.
            (Counter): A counter of variable types.
            (ExpectedTaskInputType): The string "list".

        Raises:
            ValueError: If `kind_of_in_outputs` is "starting_variables" and
                `expected_input_types` is provided; and the zip of the
                starting variables and the expected input types do not match.
        """
        normalized_values: (
            OrderedDict[str, TypeOfType] | OrderedDict[str, RuntimeVariable]
        ) = OrderedDict()
        vars_fallback_counter: Counter[str] = Counter()

        if (
            kind_of_in_outputs == "starting_variables"
            and expected_input_types is not None
            and len(in_or_outputs) != len(expected_input_types)
        ):
            msg = (
                "Starting variables and expected input types do not match."
                f"Expected input types: {expected_input_types}"
                f"Starting variables: {in_or_outputs}"
            )
            raise ValueError(msg)
        for i, var in enumerate(in_or_outputs):
            # First, let's see if we have a name for this variable. If we do,
            # we can skip the fallback mechanism.
            v_name = (
                list(expected_input_types.keys())[i]
                if expected_input_types is not None
                else None
            )

            # Otherwise, we need to use the fallback mechanism.
            if v_name is None:
                v_type = RuntimeState._get_variable_type(
                    var, kind_of_in_outputs
                )
                v_name = f"{v_type}_{vars_fallback_counter[v_type]}"
                if kind_of_in_outputs == "output_types":
                    v_name = "output_" + v_name
                vars_fallback_counter[v_type] += 1

            if kind_of_in_outputs == "starting_variables":
                optional_type_hint = (
                    {"type_hint": expected_input_types[v_name]}
                    if expected_input_types is not None
                    else {}
                )
                normalized_values[v_name] = RuntimeVariable(
                    name=v_name,
                    value=cast("ParamType", var),
                    imported=True,
                    max_var_repr_len=max_var_repr_len,
                    **optional_type_hint,
                )
            else:
                normalized_values[v_name] = var  # type: ignore[assignment]
        return normalized_values, vars_fallback_counter, "list"

    @staticmethod
    def _process_dict(
        *,
        inputs: dict[str, TypeOfType] | dict[str, ParamType],
        kind_of_in_outputs: Literal[
            "input_types", "output_types", "starting_variables"
        ],
        max_var_repr_len: int | None,
        expected_input_types: OrderedDict[str, TypeOfType] | None = None,
    ) -> tuple[
        OrderedDict[str, TypeOfType] | OrderedDict[str, RuntimeVariable],
        Counter[str],
        ExpectedTaskInputType,
    ]:
        """Process a dictionary of inputs or outputs.

        Args:
            inputs: A dictionary of types or parameters.
            kind_of_in_outputs: The kind of inputs/outputs.
            max_var_repr_len: Maximum length for a variable's repr.
            expected_input_types: The expected input types, as a dictionary of
                variable names and their types. If
                kind_of_in_outputs is "starting_variables", we will use this
                dictionary to compare the types of the starting variables with
                the expected input types.

        Returns:
            (OrderedDict): Normalized values with keys preserved.
            (Counter): A counter of variable types.
            (ExpectedTaskInputType): The string "dict".

        Raises:
            ValueError: If `kind_of_in_outputs` is "starting_variables" and
                `expected_input_types` is provided; and the keys of the
                dictionary do not match the keys of the expected input types.
        """
        normalized_values: (
            OrderedDict[str, TypeOfType] | OrderedDict[str, RuntimeVariable]
        ) = OrderedDict()
        vars_fallback_counter: Counter[str] = Counter()

        if (
            kind_of_in_outputs == "starting_variables"
            and expected_input_types is not None
            and set(inputs.keys()) != set(expected_input_types.keys())
        ):
            msg = (
                "Starting variables and expected input types do not match."
                f"Starting variables: {inputs.keys()}"
                f"Expected input types: {expected_input_types.keys()}"
            )
            raise ValueError(msg)

        for key, var in inputs.items():
            v_name = key
            check_name_is_not_reserved(v_name, kind="variable")
            if kind_of_in_outputs == "starting_variables":
                optional_type_hint = (
                    {"type_hint": expected_input_types[v_name]}
                    if expected_input_types is not None
                    else {}
                )
                normalized_values[v_name] = RuntimeVariable(
                    name=v_name,
                    value=var,
                    imported=True,
                    max_var_repr_len=max_var_repr_len,
                    **optional_type_hint,
                )
            else:
                normalized_values[v_name] = var  # type: ignore[assignment]
        vars_fallback_counter = RuntimeState.update_vars_fallback_counter(
            normalized_values, vars_fallback_counter
        )
        return normalized_values, vars_fallback_counter, "dict"

    @staticmethod
    def _process_singleton(
        *,
        in_or_output: TypeOfType | ParamType,
        kind_of_in_outputs: Literal[
            "input_types", "output_types", "starting_variables"
        ],
        max_var_repr_len: int | None,
        expected_input_types: OrderedDict[str, TypeOfType] | None = None,
    ) -> tuple[
        OrderedDict[str, TypeOfType] | OrderedDict[str, RuntimeVariable],
        Counter[str],
        ExpectedTaskInputType,
    ]:
        """Process a singleton input by wrapping it in a list.

        Args:
            in_or_output: A single type or parameter.
            kind_of_in_outputs: The kind of input/output.
            max_var_repr_len: Maximum length for a variable's repr.
            expected_input_types: The expected input types, as a dictionary of
                variable names and their types. If
                kind_of_in_outputs is "starting_variables", we will use this
                dictionary to compare the types of the starting variables with
                the expected input types.

        Returns:
            (OrderedDict): Normalized values.
            (Counter): A counter of variable types.
            (ExpectedTaskInputType): The string "singleton".
        """
        normalized_values, counter, _ = RuntimeState._process_list(
            in_or_outputs=[in_or_output],
            kind_of_in_outputs=kind_of_in_outputs,
            max_var_repr_len=max_var_repr_len,
            expected_input_types=expected_input_types,
        )
        return normalized_values, counter, "singleton"

    @overload
    @staticmethod
    def process_unstructured_inputs_or_outputs(
        in_or_outputs: list[TypeOfType]
        | dict[str, TypeOfType]
        | TypeOfType
        | None,
        kind_of_in_outputs: Literal["input_types"],
        *,
        max_var_repr_len: int | None = None,
        expected_input_types: None = None,
    ) -> tuple[
        OrderedDict[str, TypeOfType], Counter[str], ExpectedTaskInputType
    ]: ...

    @overload
    @staticmethod
    def process_unstructured_inputs_or_outputs(
        in_or_outputs: list[TypeOfType]
        | dict[str, TypeOfType]
        | TypeOfType
        | None,
        kind_of_in_outputs: Literal["output_types"],
        *,
        max_var_repr_len: int | None = None,
        expected_input_types: None = None,
    ) -> tuple[
        OrderedDict[str, TypeOfType], Counter[str], ExpectedTaskInputType
    ]: ...

    @overload
    @staticmethod
    def process_unstructured_inputs_or_outputs(
        in_or_outputs: list[ParamType] | dict[str, ParamType] | None,
        kind_of_in_outputs: Literal["starting_variables"],
        *,
        max_var_repr_len: int | None = None,
        expected_input_types: OrderedDict[str, TypeOfType] | None = None,
    ) -> tuple[
        OrderedDict[str, RuntimeVariable], Counter[str], ExpectedTaskInputType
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
        *,
        max_var_repr_len: int | None = None,
        expected_input_types: OrderedDict[str, TypeOfType] | None = None,
    ) -> tuple[
        OrderedDict[str, RuntimeVariable] | OrderedDict[str, TypeOfType],
        Counter[str],
        ExpectedTaskInputType,
    ]:
        """Process unstructured inputs or outputs to an OrderedDict.

        This function is meant to be common to all three kinds of inputs or
        outputs: `input_types`, `output_types`, and `starting_variables`:

        - `input_types`: We pass the user input for the `inputs` fields,
            which is meant to be a singleton, list or dictionary of
            TypeOfTypes. We return an [`OrderedDict`
            ][collections.OrderedDict] of [`TypeOfType`
            ][conatus._types.TypeOfType]s. That dict either keeps the keys of
            the input dictionary, or generates new keys based on the type of
            the variables.
        - `output_types`: We pass the user input for the `outputs` fields,
            and perform the same operations as for `input_types`.
        - `starting_variables`: We pass the user input for the
            `starting_variables` field, which can be a singleton, list or
            dictionary of ParamTypes. We return an [`OrderedDict`
            ][collections.OrderedDict] of [`RuntimeVariable`
            ][conatus.runtime.state.RuntimeVariable]s. That dict either keeps
            the keys of the input dictionary, or generates new keys based on
            the type of the variables. Optionally, we can pass an
            `expected_input_types` dictionary to compare the types of the
            starting variables with the expected input types.

        Args:
            in_or_outputs: The input types, output types, or starting variables.
                If `kind_of_in_outputs` is "starting_variables", this should
                be a list or dictionary of [`ParamType`
                ][conatus._types.ParamType]. We don't accept a single
                [`ParamType`][conatus._types.ParamType] because we can't tell if
                it's a list or a dictionary, and this could lead to confusion.
                If `kind_of_in_outputs` is "input_types" or "output_types",
                this should be a list or dictionary of [`TypeOfType`
                ][conatus._types.TypeOfType], or a single [`TypeOfType
                ][conatus._types.TypeOfType].
            kind_of_in_outputs: The kind of `in_or_outputs`. This should be one
                of "input_types", "output_types", or "starting_variables".
            expected_input_types: The expected input types, as an ordered
                dictionary of variable names and their types. If
                kind_of_in_outputs is "starting_variables", we will use this
                dictionary to compare the types of the starting variables with
                the expected input types.
            max_var_repr_len: The maximum length of the string
                representation of a variable.

        Returns:
            (OrderedDict[str, RuntimeVariable] | OrderedDict[str, TypeOfType]):
                If the kind_of_in_outputs is "starting_variables", we return an
                [`OrderedDict`][collections.OrderedDict] of [`RuntimeVariable`
                ][conatus.runtime.state.RuntimeVariable]s. Otherwise, we return
                an [`OrderedDict`][collections.OrderedDict] of [`TypeOfType`
                ][conatus._types.TypeOfType]s.
            (Counter[str]): The counter of the number of variables of each type.
            (ExpectedTaskInputType): The type of the starting variables, as a
                string indicating whether they were a list, a dictionary, or
                None.
        """
        match in_or_outputs:
            case None:
                return RuntimeState._process_none()

            # Every variable is given a unique name based on its type and the
            # number of variables of that type that have been seen so far.
            case list():
                return RuntimeState._process_list(
                    in_or_outputs=cast(
                        "list[TypeOfType | ParamType]", in_or_outputs
                    ),
                    kind_of_in_outputs=kind_of_in_outputs,
                    max_var_repr_len=max_var_repr_len,
                    expected_input_types=expected_input_types,
                )

            # If the starting variables are a dictionary, we use the keys as
            # variable names. We still use the counter to ensure homogeneity.
            case dict():  # pragma: no branch
                return RuntimeState._process_dict(
                    inputs=cast(
                        "dict[str, TypeOfType | ParamType]", in_or_outputs
                    ),
                    kind_of_in_outputs=kind_of_in_outputs,
                    max_var_repr_len=max_var_repr_len,
                    expected_input_types=expected_input_types,
                )

            # If the starting variables are a single type or parameter, we
            # wrap it in a list and call the list case.
            case _:
                return RuntimeState._process_singleton(
                    in_or_output=in_or_outputs,
                    kind_of_in_outputs=kind_of_in_outputs,
                    max_var_repr_len=max_var_repr_len,
                    expected_input_types=expected_input_types,
                )

    @staticmethod
    def get_first_step(
        variables: OrderedDict[str, RuntimeVariable],
    ) -> RuntimeStateStep:
        """Get the first step.

        Args:
            variables: The variables.

        Returns:
            RuntimeStateStep: The first step.
        """
        instructions: list[
            RuntimeJSONInstruction | RuntimePythonInstruction
        ] = [
            RuntimeJSONInstruction(
                action_name="import_variable",
                arguments={"_": variable.name},
                results=[(variable.name, variable.type_hint)],
            )
            for variable in variables.values()
        ]
        return RuntimeStateStep(instructions=instructions, step_number=0)

    @staticmethod
    def normalize_starting_variables(
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | OrderedDict[str, RuntimeVariable]
        | None,
        *,
        max_var_repr_len: int | None = None,
        vars_fallback_counter: Counter[str] | None = None,
        expected_input_types: OrderedDict[str, TypeOfType] | None = None,
    ) -> tuple[OrderedDict[str, RuntimeVariable], Counter[str]]:
        """Initialize and normalize the starting variables.

        We normalize the starting variables to an [`OrderedDict`
        ][collections.OrderedDict] of [`RuntimeVariable`
        ][conatus.runtime.variable.RuntimeVariable]s and a
        [`Counter`][collections.Counter] of the number of variables of each
        type.

        If that's already the case, we just return the starting variables with
        the [`Counter`][collections.Counter].

        Args:
            starting_variables: The starting variables.
            max_var_repr_len: The maximum length of the string
                representation of a variable.
            vars_fallback_counter: The counter of the number of variables of
                each type.
            expected_input_types: The expected input types, as a dictionary of
                variable names and their types. If provided, we will use this
                dictionary to compare the types of the starting variables with
                the expected input types.

        Returns:
            (OrderedDict[str, RuntimeVariable]): The variables.
            (Counter[str]): The counter of the number of variables of each type.
        """
        if isinstance(starting_variables, OrderedDict) and all(
            isinstance(var, RuntimeVariable)
            for var in starting_variables.values()
        ):
            starting_variables = cast(
                "OrderedDict[str, RuntimeVariable]", starting_variables
            )
            variables: OrderedDict[str, RuntimeVariable] = starting_variables
            vars_fallback_counter = RuntimeState.update_vars_fallback_counter(
                variables, vars_fallback_counter
            )
        else:
            starting_variables = cast(
                "list[ParamType] | dict[str, ParamType]", starting_variables
            )
            variables, vars_fallback_counter, _ = (
                RuntimeState.process_unstructured_inputs_or_outputs(
                    in_or_outputs=starting_variables,
                    kind_of_in_outputs="starting_variables",
                    max_var_repr_len=max_var_repr_len,
                    expected_input_types=expected_input_types,
                )
            )
        return variables, vars_fallback_counter

    def repr_at_step(self, var_name: str, step: int) -> str:
        """Get the repr of the value of the variable at a given step.

        Args:
            var_name: The name of the variable.
            step: The step number.

        Returns:
            str: The repr of the value of the variable at the given step.
        """
        return self.variables[var_name].repr_at_step(step)

    # TODO(lemeb): Add a `type_hint` parameter that enables the user to specify
    # the type hint of the result. This can be used to ensure that the type
    # hint specified in the action is passed to the code properly.
    # CTUS-64
    def add_result(self, result: ParamType) -> RuntimeVariable:
        """Add a result to the state.

        Args:
            result: The result to add.

        Returns:
            RuntimeVariable: The variable that was added.
        """
        type_hint = type(result).__name__.lower()
        if type_hint not in self.vars_fallback_counter:
            self.vars_fallback_counter[type_hint] = 0
        else:
            self.vars_fallback_counter[type_hint] += 1
        var_name = f"{type_hint}_{self.vars_fallback_counter[type_hint]}"
        self.variables[var_name] = RuntimeVariable(
            name=var_name,
            value=result,
            imported=False,
        )
        return self.variables[var_name]

    def add_json_instruction(
        self,
        action_name: str,
        params: dict[str, JSONType | RuntimeVariable],
        rets: list[tuple[str, TypeOfType]],
    ) -> None:
        """Add a JSON instruction to the state.

        !!! warning "This method does not modify the step number."

            This method does not modify the step number. If you want to add an
            instruction to a new step, you need to explicitly increment the
            step number by incrementing [`step_count`
            ][conatus.runtime.state.RuntimeState.step_count].

        Args:
            action_name: The name of the action to execute.
            params: The paramters to pass to the action, as represented in
                the JSON passed by the AI model. If the AI model passes a
                variable, you should ensure that it is passed as a
                [`RuntimeVariable`][conatus.runtime.state.RuntimeVariable].
            rets: The return variables of the action, as a list of tuples. The
                first element of the tuple is the name of the return variable,
                and the second element is the type hint of the return variable.
        """
        self.add_instruction(
            RuntimeJSONInstruction(
                action_name=action_name, arguments=params, results=rets
            )
        )

    def add_python_instruction(self, snippet: str) -> None:
        """Add a Python instruction to the state.

        !!! warning "This method does not modify the step number."

            This method does not modify the step number. If you want to add an
            instruction to a new step, you need to explicitly increment the
            step number by incrementing [`step_count`
            ][conatus.runtime.state.RuntimeState.step_count].

        Args:
            snippet: The snippet, as passed by the AI model.
        """
        self.add_instruction(RuntimePythonInstruction(snippet))

    def add_instruction(
        self, instruction: RuntimeJSONInstruction | RuntimePythonInstruction
    ) -> None:
        """Add an instruction to the state.

        You can use this method if you have your instruction already in the
        correct format; otherwise, feel free to use [`add_json_instruction`
        ][conatus.runtime.state.RuntimeState.add_json_instruction] or
        [`add_python_instruction`][conatus.runtime.state.RuntimeState.add_python_instruction].

        !!! warning "This method does not modify the step number."

            This method does not modify the step number. If you want to add an
            instruction to a new step, you need to explicitly increment the
            step number by incrementing [`step_count`
            ][conatus.runtime.state.RuntimeState.step_count].

        Args:
            instruction: The instruction to add.
        """
        self.last_step.instructions.append(instruction)

    @property
    def last_step(self) -> RuntimeStateStep:
        """Get the last step."""
        if self.step_count not in self.steps:
            self.steps[self.step_count] = RuntimeStateStep(
                instructions=[], step_number=self.step_count
            )
        return self.steps[self.step_count]

    def dump_variables(self) -> dict[str, ParamType]:
        """Dump the variables.

        This is useful to define a `locals` dictionary for the
        [`exec`][exec] function.

        Returns:
            A dictionary of variable names and their values.
        """
        return {var.name: var.value for var in self.variables.values()}

    def __init__(
        self,
        starting_variables: list[ParamType]
        | dict[str, ParamType]
        | OrderedDict[str, RuntimeVariable]
        | None,
        *,
        config: ConsolidatedTaskConfig,
        expected_input_types: OrderedDict[str, TypeOfType] | None = None,
    ) -> None:
        """Initialize the RuntimeState.

        Args:
            starting_variables: The starting variables.
            config: The configuration of the run.
            expected_input_types: The expected input types, as a dictionary of
                variable names and their types. If provided, we will use this
                dictionary to compare the types of the starting variables with
                the expected input types.
        """
        variables, vars_fallback_counter = self.normalize_starting_variables(
            starting_variables,
            max_var_repr_len=config.max_var_repr_len,
            expected_input_types=expected_input_types,
        )
        first_step = self.get_first_step(variables)
        self.variables = variables
        self.vars_fallback_counter = vars_fallback_counter
        self.step_count = 0
        self.steps = OrderedDict({0: first_step})
