"""Instructions for the [`Runtime`][conatus_core.runtime.runtime.Runtime]."""

import sys
from abc import ABC, abstractmethod
from dataclasses import (
    dataclass,
    field,
)

from conatus_common._types import (
    TypeOfType,
)
from conatus_common.common_processing import (
    generate_import_statement,
)
from conatus_common.common_types import JSONType
from toolslurp.utils.type_hint_handling import process_typehint

from conatus_core.runtime.variable import RuntimeVariable

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


class RuntimeInstruction(ABC):
    """Instruction for the [`Runtime`][conatus_core.runtime.runtime.Runtime].

    There are two types of instructions that are executable by the [`Runtime`
    ][conatus_core.runtime.runtime.Runtime]:

    * [`RuntimeJSONInstruction`
    ][conatus_core.runtime.instruction.RuntimeJSONInstruction],
    which are structured instructions that are sent through the function
    calling capabilities of an AI model.
    * [`RuntimePythonInstruction`
      ][conatus_core.runtime.instruction.RuntimePythonInstruction],
      which is essentially a piece of Python code.

    Each of these classes has a `code` method, which returns the code of the
    instruction. This will be essentially for replaying the run.

    !!! note "No execution capabilities"

        This class, and its subclasses, do not have any execution capabilities.
        The actual execution is done by the [`Runtime`
        ][conatus_core.runtime.runtime.Runtime] class. Treat this class as a
        piece
        of code.

        We're doing this in large part to avoid circular imports. See the
        documentation of
        [`RuntimeState`][conatus_core.runtime.state.RuntimeState]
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
    from conatus_core.runtime.state import RuntimeJSONInstruction

    instruction = RuntimeJSONInstruction(
        action_name="search_google",
        arguments={"query": "What happens if you eat soap?"},
        returns=[("result", str)],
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

    The arguments can be either a
    [`JSONType`][conatus_core.runtime.state.JSONType]
    or a [`RuntimeVariable`][conatus_core.runtime.state.RuntimeVariable].
    """

    returns: list[tuple[str, TypeOfType]]
    """The return variables of the action, in the format (name, type_hint)."""

    stdout_output: str | None = None
    """The output of the code snippet to stdout, if any."""

    stderr_output: str | None = None
    """The output of the code snippet to stderr, if any."""

    modified_variables: list[str] = field(default_factory=list)
    """The variables that were modified by the code snippet."""

    execution_successful: bool = False
    """Whether the execution of the instruction was successful."""

    passive: bool = False
    """Whether the instruction comes from a passive action.

    Passive actions (see [`Action.passive`][toolslurp.action.Action.passive])
    exist to inform the model about the state of the world mid-run. Their
    result is surfaced to the model like any other result, but the instruction
    is omitted from the generated, model-free code (see [`RuntimeStateStep.code`
    ][conatus_core.runtime.state.RuntimeStateStep.code]) unless a recorded
    instruction references one of its return variables.
    """

    @staticmethod
    def argument_to_str(argument: JSONType | RuntimeVariable) -> str:
        """Convert an argument to a string.

        This is necessary to print instructions as if it was Python code.

        If the argument is a [`RuntimeVariable`
        ][conatus_core.runtime.variable.RuntimeVariable], we return the name of
        the
        variable.

        If the argument is a string, we return the string itself, in quotes.

        Otherwise, we return the string representation of the argument.

        # Example

        ```python
        from conatus_core.runtime.state import RuntimeJSONInstruction
        from conatus_core.runtime.variable import RuntimeVariable

        variable = RuntimeVariable(name="variable", value="value")
        assert RuntimeJSONInstruction.argument_to_str(variable) == "variable"
        assert RuntimeJSONInstruction.argument_to_str("string") == "'string'"
        assert RuntimeJSONInstruction.argument_to_str(1) == "1"
        ```

        Returns:
            str: The string representation of the argument.
        """
        if isinstance(argument, RuntimeVariable):
            return argument.name
        if isinstance(argument, str):
            return repr(argument)
        return str(argument)

    @override
    def code(self) -> str:
        """Get the Python code of the instruction.

        A few rules:

        - If the action has no return value, the code will be:

          ```text
          _ = fn(arg0=variable_0, arg1="value_1")
          ```

        - If the action has one return value, the code will be:

          ```text
          result: type = fn(arg0=variable_0, arg1="value_1")
          ```

        - If the action has multiple return values, the code will be:

          ```text
          result1: type1
          result2: type2
          result1, result2 = fn(arg0=variable_0, arg1="value_1")
          ```

        Returns:
            str: The Python code of the instruction.
        """
        results_part: str
        type_hint_str: str
        if not self.returns:
            results_part = "_"
        elif len(self.returns) == 1:
            type_hint_str = process_typehint(
                self.returns[0][1],
                return_type="str",
                allow_qualified_names=False,
            )
            results_part = f"{self.returns[0][0]}: {type_hint_str}"
        else:
            results_part = ""
            for name, type_hint in self.returns:
                type_hint_str = process_typehint(
                    type_hint, return_type="str", allow_qualified_names=False
                )
                results_part += f"{name}: {type_hint_str}\n"
            results_part = results_part.rstrip("\n")
            results_part += "\n"
            results_part += ", ".join(f"{name}" for name, _ in self.returns)

        arguments_part = ", ".join(
            self.argument_to_str(value)
            if name == "_"
            else f"{name}={self.argument_to_str(value)}"
            for name, value in self.arguments.items()
            if name != "return"
        )
        return f"{results_part} = {self.action_name}({arguments_part})"

    @override
    def import_statements(self) -> list[tuple[str, str]]:
        """Get the import statements for the instruction.

        Returns:
            list[tuple[str, str]]: The import statements for the instruction.
        """
        all_types: set[type] = set()
        for _, type_hint in self.returns:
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


@dataclass
class RuntimePythonInstruction(RuntimeInstruction):
    """An instruction for the agent that is a Python code snippet.

    ```python
    from conatus_core.runtime.state import RuntimePythonInstruction

    code_snippet = "result = 10093/100"
    instruction = RuntimePythonInstruction(code_snippet)
    assert instruction.code() == code_snippet
    ```
    """

    snippet: str
    """The Python code of the instruction."""

    stdout_output: str | None = None
    """The output of the code snippet to stdout, if any."""

    stderr_output: str | None = None
    """The output of the code snippet to stderr, if any."""

    modified_variables: list[str] = field(default_factory=list)
    """The variables that were modified by the code snippet."""

    execution_successful: bool = False
    """Whether the execution of the instruction was successful."""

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
