"""Tests to ensure that running instructions works as expected.

Also tests that 'RuntimeJSONInstruction' and 'RuntimePythonInstruction'
work as expected.
"""
# pyright: reportPrivateUsage=false

import os
from collections import OrderedDict
from typing import TYPE_CHECKING, cast

import pandas as pd
import pytest

from conatus_common.errors import AvailableActionNotFoundError
from conatus_core.runtime.instruction import (
    RuntimeJSONInstruction,
    RuntimePythonInstruction,
)
from conatus_core.runtime.runtime import Runtime
from conatus_core.runtime.state import RuntimeStateStep
from conatus_core.runtime.variable import RuntimeVariable
from conatus_core.tasks.callable_parsing.runtime import (
    generate_state_and_runtime,
)
from conatus_core.tasks.config import ConsolidatedTaskConfig, TaskConfig
from conatus_core.tasks.default import Task
from conatus_llm.inputs_outputs.messages import ToolResponseAIMessage
from conatus_llm.inputs_outputs.tool_calls import AIToolCall
from toolslurp.decorators import action

if TYPE_CHECKING:
    from conatus_common._types import ParamType
    from conatus_common.common_types import JSONType

os.environ["OPENAI_API_KEY"] = "fake"


################################################################################
# FIXTURES
################################################################################


def simple_callable(  # type: ignore[empty-body] # pragma: no cover
    arg0: int,  # pyright: ignore[reportUnusedParameter]
    arg1: str,  # pyright: ignore[reportUnusedParameter]
) -> tuple[int, str]: ...


@pytest.fixture
def simplest_task() -> Task[None, []]:
    return Task[None, []](
        description="task",
        name="task",
        actions=[action(simple_callable)],
    )


@action
def echo_with_df(df: pd.DataFrame) -> str:
    """Echo the DataFrame.

    Args:
        df: The DataFrame to echo.

    Returns:
        The DataFrame.
    """
    return repr(df)


@action
def echo(text: str) -> tuple[bool, str]:
    """Echo the text.

    Args:
        text: The text to echo.

    Returns:
        (bool): Whether the text was echoed.
        (str): The text.
    """
    return True, text


@action
def echo_with_none_args(text_or_none: str | None, text: str = "hola") -> str:
    """Echo the text.

    Args:
        text: The text to echo.

    Returns:
        The text.
    """
    return f"{text} {text_or_none}"


@action
def assert_false() -> None:
    """Assert False.

    Raises:
        AssertionError: Always.
    """
    raise AssertionError


def test_echo_with_df() -> None:
    df = pd.DataFrame({"a": [1, 2, 3]})
    assert echo_with_df(df) == repr(df)


@action
def multiply_all_values_by_2(df: pd.DataFrame) -> pd.DataFrame:
    """Multiply all values in the DataFrame by 2.

    Args:
        df: The DataFrame to multiply.

    Returns:
        The DataFrame with all values multiplied by 2.
    """
    return df * 2


@action
def two_as_string_or_int(*, i_want_string: bool = True) -> str | int:
    """Return 2 as a string or an int.

    Args:
        i_want_string: Whether to return "2" if i_want_string else 2

    Returns:
        "2" if i_want_string else 2
    """
    return "2" if i_want_string else 2


################################################################################
# RUNTIME JSON INSTRUCTION TESTS
################################################################################


def test_runtime_for_task_instruction_python_call() -> None:
    instruction = RuntimeJSONInstruction(
        action_name="python_call",
        arguments={
            "arg0": "1",
            "arg1": '"hello"',
        },
        returns=[
            ("result0", int),
            ("result1", pd.DataFrame),
        ],
        execution_successful=True,
    )
    assert instruction.code() == (
        "result0: int\n"
        "result1: DataFrame\n"
        "result0, result1 = python_call("
        "arg0='1', arg1='\"hello\"')"
    )


def test_json_instruction_no_args_no_returns_code() -> None:
    json_instruction = RuntimeJSONInstruction(
        action_name="new_callable", arguments={}, returns=[]
    )
    assert json_instruction.code() == "_ = new_callable()"


def test_json_instruction_with_runtime_variable_arg() -> None:
    json_instruction = RuntimeJSONInstruction(
        action_name="new_callable",
        arguments={"arg0": RuntimeVariable("variable0", 10)},
        returns=[],
    )
    assert json_instruction.code() == "_ = new_callable(arg0=variable0)"


def test_json_instruction_import_statement() -> None:
    json_instruction = RuntimeJSONInstruction(
        action_name="new_callable",
        arguments={"arg0": RuntimeVariable("variable0", 10)},
        returns=[("new_var", pd.DataFrame)],
    )
    assert json_instruction.import_statements() == [
        ("pandas.core.frame", "DataFrame"),
    ]


def test_json_instruction_import_statement_builtin() -> None:
    json_instruction = RuntimeJSONInstruction(
        action_name="new_callable",
        arguments={"arg0": RuntimeVariable("variable0", 10)},
        returns=[("new_var", int)],
    )
    assert json_instruction.import_statements() == []


def test_json_instruction_with_forwardref_import_statement() -> None:
    json_instruction = RuntimeJSONInstruction(
        action_name="new_callable",
        arguments={"arg0": RuntimeVariable("variable0", 10)},
        returns=[("new_var", "type_forward_ref")],
    )
    assert json_instruction.import_statements() == []


################################################################################
# RUNTIME INSTRUCTION PROCESSING TESTS
# (Not associated to a task -- see below for runtimes associated to a task)
################################################################################


def test_runtime_process_json_instruction_arguments() -> None:
    df = pd.DataFrame({"a": [1, 2, 3]})
    runtime = Runtime(
        actions=[echo_with_df],
        starting_variables={"df": df},
        config=TaskConfig(),
    )
    instruction_arguments, action_arguments = (
        runtime.process_json_instruction_arguments(
            "echo_with_df",
            {"df": "<<var:df>>"},
        )
    )
    assert instruction_arguments == {
        "df": RuntimeVariable("df", df, imported=True)
    }
    assert action_arguments == {"df": df}


def test_runtime_state_add_json_instruction_eq_add_instruction() -> None:
    runtime = Runtime(actions=[], config=TaskConfig())
    runtime.state.add_instruction(
        RuntimeJSONInstruction(
            action_name="simple_callable", arguments={}, returns=[]
        )
    )
    runtime.state.add_json_instruction(
        action_name="simple_callable", arguments={}, returns=[]
    )
    assert (
        runtime.state.steps[0].instructions[0]
        == runtime.state.steps[0].instructions[1]
    )


def test_runtime_state_add_python_instruction_eq_add_instruction() -> None:
    runtime = Runtime(actions=[], config=TaskConfig())
    runtime.state.add_instruction(RuntimePythonInstruction("print('hello')"))
    runtime.state.add_python_instruction("print('hello')")
    assert (
        runtime.state.steps[0].instructions[0]
        == runtime.state.steps[0].instructions[1]
    )


def test_runtime_process_json_instruction_arguments_with_none_args() -> None:
    # By default, the LLM will pass an argument for every parameter, and so
    # 'None' is supposed to be a flag that the parameter has no value.
    # So we make the difference based on the signature of the function.
    runtime = Runtime(
        actions=[echo_with_none_args],
        config=TaskConfig(),
    )
    instruction_arguments, action_arguments = (
        runtime.process_json_instruction_arguments(
            "echo_with_none_args",
            {"text": None, "text_or_none": None},
        )
    )
    assert instruction_arguments == {
        "text_or_none": None,
    }
    assert action_arguments == {
        "text_or_none": None,
    }


################################################################################
# RUNTIME STATE STEP TESTS
################################################################################


def test_runtime_for_task_step_python_call() -> None:
    instruction = RuntimeJSONInstruction(
        action_name="python_call",
        arguments={
            "arg0": "1",
            "arg1": '"hello"',
        },
        returns=[
            ("result10", int),
            ("result11", pd.DataFrame),
        ],
        execution_successful=True,
    )
    instruction2 = RuntimeJSONInstruction(
        action_name="another_python_call",
        arguments={
            "arg0": "1",
            "arg1": "var_name",
        },
        returns=[
            ("result20", int),
            ("result21", pd.DataFrame),
        ],
        execution_successful=True,
    )
    step = RuntimeStateStep(
        instructions=[instruction, instruction2],
        step_number=0,
    )
    assert step.code() == (
        "# Step 0\n"
        "result10: int\n"
        "result11: DataFrame\n"
        "result10, result11 = python_call("
        "arg0='1', arg1='\"hello\"')\n"
        "result20: int\n"
        "result21: DataFrame\n"
        "result20, result21 = another_python_call("
        "arg0='1', arg1='var_name')"
    )


################################################################################
# RUNTIME ASSOCIATED TO A TASK TESTS -- ADDING A RESULT
################################################################################


def test_runtime_for_task_add_result(simplest_task: Task[None, []]) -> None:
    agent = simplest_task
    value = 10
    state, _ = generate_state_and_runtime(
        task=cast("Task[ParamType, ...]", agent)
    )
    _ = state.add_result(value)
    assert state.variables.keys() == {"int_0"}
    assert state.variables["int_0"].value == value
    assert state.variables["int_0"].name == "int_0"
    assert state.variables["int_0"].type_hint is int
    assert state.variables["int_0"].imported is False
    assert state.variables["int_0"].value_repr_history == [(0, ("10", None))]
    second_value = 1000
    _ = state.add_result(second_value)
    assert state.variables.keys() == {"int_0", "int_1"}
    assert state.variables["int_1"].value == second_value
    assert state.variables["int_1"].name == "int_1"
    assert state.variables["int_1"].type_hint is int
    assert state.variables["int_1"].imported is False
    assert state.variables["int_1"].value_repr_history == [(0, ("1000", None))]


################################################################################
# RUNTIME ASSOCIATED TO A TASK TESTS -- ADDING INSTRUCTIONS
################################################################################


def test_runtime_for_task_add_json_instruction(
    simplest_task: Task[None, []],
) -> None:
    agent = simplest_task
    state, _ = generate_state_and_runtime(
        task=cast("Task[ParamType, ...]", agent)
    )
    state.step_count += 1
    state.add_instruction(
        RuntimeJSONInstruction(
            action_name="simple_callable",
            arguments={
                "arg0": "10",
                "arg1": '"hello"',
            },
            returns=[
                ("result0", int),
                ("result1", str),
            ],
            execution_successful=True,
        )
    )
    assert len(state.steps[0].instructions) == 0
    json_instruction_1 = state.steps[1].instructions[0]
    assert isinstance(json_instruction_1, RuntimeJSONInstruction)
    assert json_instruction_1.action_name == "simple_callable"
    assert json_instruction_1.arguments == {
        "arg0": "10",
        "arg1": '"hello"',
    }


def test_runtime_for_task_add_json_instruction_and_print_as_python_call(
    simplest_task: Task[None, []],
) -> None:
    agent = simplest_task
    state, _ = generate_state_and_runtime(
        task=cast("Task[ParamType, ...]", agent)
    )
    state.step_count += 1
    state.add_instruction(
        RuntimeJSONInstruction(
            action_name="another_callable_with_bool_args",
            arguments={
                "arg0": True,
                "arg1": False,
            },
            returns=[
                ("result0", int),
                ("result1", str),
            ],
            execution_successful=True,
        )
    )

    assert len(state.steps[0].instructions) == 0
    json_instruction_1 = state.steps[1].instructions[0]
    assert isinstance(json_instruction_1, RuntimeJSONInstruction)
    assert json_instruction_1.action_name == "another_callable_with_bool_args"
    assert json_instruction_1.arguments == {
        "arg0": True,
        "arg1": False,
    }

    assert state.code() == (
        "# Step 0 -- No variables imported\n"
        "\n"
        "# Step 1\n"
        "result0: int\n"
        "result1: str\n"
        "result0, result1 = another_callable_with_bool_args("
        "arg0=True, arg1=False)"
    )


def test_runtime_for_task_add_json_instruction_and_get_last_step(
    simplest_task: Task[None, []],
) -> None:
    agent = simplest_task
    state, _ = generate_state_and_runtime(
        task=cast("Task[ParamType, ...]", agent)
    )
    state.step_count += 1
    state.add_instruction(
        RuntimeJSONInstruction(
            action_name="simple_callable",
            arguments={"arg0": "10", "arg1": '"hello"'},
            returns=[("result0", int), ("result1", str)],
            execution_successful=True,
        )
    )
    state.add_instruction(
        RuntimeJSONInstruction(
            action_name="more_complex_callable",
            arguments={"my_arg": "1000", "my_other_arg": '"hello!!"'},
            returns=[("int_0", int), ("str_1", str)],
        )
    )
    assert state.last_step == RuntimeStateStep(
        instructions=[
            RuntimeJSONInstruction(
                action_name="simple_callable",
                arguments={"arg0": "10", "arg1": '"hello"'},
                returns=[("result0", int), ("result1", str)],
                execution_successful=True,
            ),
            RuntimeJSONInstruction(
                action_name="more_complex_callable",
                arguments={"my_arg": "1000", "my_other_arg": '"hello!!"'},
                returns=[("int_0", int), ("str_1", str)],
                execution_successful=False,
            ),
        ],
        step_number=1,
    )
    assert state.code(include_failed=True) == (
        "# Step 0 -- No variables imported\n"
        "\n"
        "# Step 1\n"
        "result0: int\n"
        "result1: str\n"
        "result0, result1 = simple_callable(arg0='10', "
        "arg1='\"hello\"')\n"
        "# Failed to execute:\n"
        "# int_0: int\n"
        "# str_1: str\n"
        "# int_0, str_1 = more_complex_callable(my_arg='1000', "
        "my_other_arg='\"hello!!\"')"
    )


def test_runtime_for_task_add_python_instruction(
    simplest_task: Task[None, []],
) -> None:
    agent = simplest_task
    state, _ = generate_state_and_runtime(
        task=cast("Task[ParamType, ...]", agent)
    )
    state.step_count += 1
    state.add_python_instruction(
        "print('hello')",
    )
    assert state.last_step.instructions[0].code() == "print('hello')"
    assert isinstance(state.last_step.instructions[0], RuntimePythonInstruction)
    assert state.last_step.instructions[0].snippet == "print('hello')"
    assert state.last_step.step_number == 1


def test_runtime_for_task_add_generic_instruction(
    simplest_task: Task[None, []],
) -> None:
    agent = simplest_task
    state, _ = generate_state_and_runtime(
        task=cast("Task[ParamType, ...]", agent)
    )
    state.step_count += 1
    json_instruction = RuntimeJSONInstruction(
        action_name="simple_callable",
        arguments={"arg0": "10", "arg1": '"hello"'},
        returns=[("result0", int), ("result1", str)],
        execution_successful=True,
    )
    state.add_instruction(json_instruction)
    python_instruction = RuntimePythonInstruction("print('hello')")
    python_instruction.execution_successful = True
    state.add_instruction(python_instruction)
    assert state.last_step == RuntimeStateStep(
        instructions=[json_instruction, python_instruction],
        step_number=1,
    )
    assert state.code() == (
        "# Step 0 -- No variables imported\n"
        "\n"
        "# Step 1\n"
        "result0: int\n"
        "result1: str\n"
        "result0, result1 = simple_callable(arg0='10', "
        "arg1='\"hello\"')\n"
        "print('hello')"
    )


def test_runtime_for_task_add_instruction_with_imports() -> None:
    task_with_starting_variables: Task[None, []] = Task(
        name="task",
        description="task",
        actions=[action(simple_callable)],
        starting_variables={
            "df": pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]}),
            "value": 10,
        },
    )
    state, _ = generate_state_and_runtime(
        task=cast("Task[ParamType, ...]", task_with_starting_variables)
    )
    state.step_count += 1
    json_instruction = RuntimeJSONInstruction(
        action_name="simple_callable",
        arguments={"arg0": "10", "arg1": '"hello"'},
        returns=[("result0", int), ("result1", str)],
        execution_successful=True,
    )
    state.add_instruction(json_instruction)
    json_instruction2 = RuntimeJSONInstruction(
        action_name="simple_callable_one_result",
        arguments={"arg0": "10", "arg1": '"hello"'},
        returns=[("result2", pd.DataFrame)],
        execution_successful=True,
    )
    state.add_instruction(json_instruction2)
    python_instruction = RuntimePythonInstruction("print('hello')")
    python_instruction.execution_successful = True
    state.add_instruction(python_instruction)
    assert state.last_step == RuntimeStateStep(
        instructions=[json_instruction, json_instruction2, python_instruction],
        step_number=1,
    )
    assert state.code() == (
        "from pandas.core.frame import DataFrame\n"
        "# Step 0\n"
        "df: DataFrame = import_variable('df')\n"
        "value: int = import_variable('value')\n"
        "# Step 1\n"
        "result0: int\n"
        "result1: str\n"
        "result0, result1 = simple_callable(arg0='10', "
        "arg1='\"hello\"')\n"
        "result2: DataFrame = simple_callable_one_result(arg0='10', "
        "arg1='\"hello\"')\n"
        "print('hello')"
    )


def test_runtime_for_task_instruction_with_variables_passed_at_runtime() -> (
    None
):
    # NOTE: As you can see, what we get in the code at the end of this
    # is not the type hint but the actual type. This will be corrected
    # in the future.
    task_with_starting_variables: Task[
        None, [pd.DataFrame, OrderedDict[str, str]]
    ] = Task(
        name="task",
        description="task",
        actions=[action(simple_callable)],
        inputs={"df": pd.DataFrame, "dict_str": OrderedDict[str, str]},
    )
    state, _ = generate_state_and_runtime(
        definition=task_with_starting_variables.definition,
        config=task_with_starting_variables.config,
        df=pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]}),
        dict_str=OrderedDict({"a": "1", "b": "2"}),
    )
    state.step_count += 1
    json_instruction = RuntimeJSONInstruction(
        action_name="simple_callable",
        arguments={"arg0": "10", "arg1": '"hello"'},
        returns=[("result0", int), ("result1", str)],
        execution_successful=True,
    )
    state.add_instruction(json_instruction)
    python_instruction = RuntimePythonInstruction("print('hello')")
    python_instruction.execution_successful = True
    state.add_instruction(python_instruction)
    assert state.last_step == RuntimeStateStep(
        instructions=[json_instruction, python_instruction],
        step_number=1,
    )
    assert state.code() == (
        "from pandas.core.frame import DataFrame\n"
        "from collections import OrderedDict\n"
        "# Step 0\n"
        "df: DataFrame = import_variable('df')\n"
        "dict_str: OrderedDict[str, str] = import_variable('dict_str')\n"
        "# Step 1\n"
        "result0: int\n"
        "result1: str\n"
        "result0, result1 = simple_callable(arg0='10', "
        "arg1='\"hello\"')\n"
        "print('hello')"
    )


################################################################################
# RUNTIME ASSOCIATED TO A TASK TESTS -- NO INSTRUCTIONS
################################################################################


def test_runtime_for_task_no_instructions(
    simplest_task: Task[None, []],
) -> None:
    state, _ = generate_state_and_runtime(
        task=cast("Task[ParamType, ...]", simplest_task)
    )
    assert state.last_step == RuntimeStateStep(
        instructions=[],
        step_number=0,
    )
    state.step_count += 1
    assert state.last_step == RuntimeStateStep(
        instructions=[],
        step_number=1,
    )


################################################################################
# RUNTIME RUNNING INSTRUCTIONS TESTS
################################################################################


def test_runtime_run_code_is_correct_even_with_failed_instructions() -> None:
    runtime: Runtime = Runtime(
        actions=[multiply_all_values_by_2, two_as_string_or_int],  # type: ignore[arg-type]
        config=ConsolidatedTaskConfig(TaskConfig()),
        expected_input_types=OrderedDict({"df": pd.DataFrame}),
        starting_variables={"df": pd.DataFrame({"a": [1, 2, 3]})},
    )
    raw_llm_instruction: dict[str, dict[str, JSONType]] = {
        "multiply_all_values_by_2": {"df": "<<var:df>>"},
        "two_as_string_or_int": {"i_want_string": True},
    }
    runtime.state.step_count += 1
    for action_name, arguments in raw_llm_instruction.items():
        success, response = runtime.run_json_instruction(action_name, arguments)
        assert success
        assert response.role == "tool"
        assert response.tool_call_id is None
        assert response.for_computer_use is False
    runtime.state.step_count += 1
    success = runtime.run_code_instruction("assert False")
    assert not success

    assert runtime.state.code() == (
        "from pandas.core.frame import DataFrame\n"
        "# Step 0\n"
        "df: DataFrame = import_variable('df')\n"
        "# Step 1\n"
        "dataframe_0: DataFrame = multiply_all_values_by_2(df=df)\n"
        "str_0: str = two_as_string_or_int(i_want_string=True)"
    )
    assert runtime.state.code(include_failed=True) == (
        "from pandas.core.frame import DataFrame\n"
        "# Step 0\n"
        "df: DataFrame = import_variable('df')\n"
        "# Step 1\n"
        "dataframe_0: DataFrame = multiply_all_values_by_2(df=df)\n"
        "str_0: str = two_as_string_or_int(i_want_string=True)\n"
        "# Step 2\n"
        "# Failed to execute:\n"
        "# assert False"
    )


def test_runtime_run_wrong_var_or_ref_in_json_instruction() -> None:
    runtime = Runtime(actions=[echo], config=TaskConfig())
    instruction = RuntimeJSONInstruction(
        action_name="echo",
        arguments={"text": "<<var:df>>"},
        returns=[],
    )
    runtime.state.step_count += 1
    runtime.state.add_instruction(instruction)
    success, _ = runtime.run_json_instruction("echo", {"text": "<<var:df>>"})
    assert success

    str_var = (
        "str_0",
        RuntimeVariable(
            name="str_0",
            type_hint=str,
            value="<<var:df>>",
            imported=False,
            initial_step=1,
        ),
    )
    bool_var = (
        "bool_0",
        RuntimeVariable(
            name="bool_0",
            type_hint=bool,
            value=True,
            imported=False,
            initial_step=1,
        ),
    )
    assert runtime.state.variables == OrderedDict([bool_var, str_var])
    assert runtime.state.variables["str_0"].value_repr_history == [
        (1, ("'<<var:df>>'", None))
    ]
    assert runtime.state.variables["bool_0"].value_repr_history == [
        (1, ("True", None))
    ]


def test_runtime_run_json_instruction_with_assert_false() -> None:
    runtime = Runtime(actions=[assert_false], config=TaskConfig())
    instruction = RuntimeJSONInstruction(
        action_name="assert_false",
        arguments={},
        returns=[],
    )
    runtime.state.step_count += 1
    runtime.state.add_instruction(instruction)
    success, response = runtime.run_json_instruction("assert_false", {})
    assert not success
    assert "The action you provided raised the following error" in str(
        response.content.get("stderr", "")
    )


def test_runtime_run() -> None:
    runtime = Runtime(
        actions=[echo, assert_false],  # type: ignore[arg-type]
        config=TaskConfig(),
    )
    success, _ = runtime.run(
        code_snippets=["new_var = str(10)"],
        tool_calls=[
            AIToolCall(
                call_id="blah",
                name="echo",
                returned_arguments={"text": "<<var:new_var>>"},
            ),
            AIToolCall(
                call_id="oh_hey",
                name="assert_false",
                returned_arguments={},
            ),
        ],
    )
    assert not success
    assert runtime.state.variables == OrderedDict(
        [
            (
                "new_var",
                RuntimeVariable(
                    "new_var", "10", imported=False, initial_step=1
                ),
            ),
            (
                "bool_0",
                RuntimeVariable(
                    "bool_0", value=True, imported=False, initial_step=1
                ),
            ),
            (
                "str_0",
                RuntimeVariable("str_0", "10", imported=False, initial_step=1),
            ),
        ]
    )
    assert runtime.compatible_variables_matrix == {
        "echo$text": {"new_var", "str_0"}
    }
    assert runtime.action_availability.always == ["echo", "assert_false"]
    assert runtime.action_availability.sometimes == []
    assert runtime.action_availability.now == ["echo", "assert_false"]
    assert runtime.action_availability.not_now == []


def test_runtime_run_with_bad_code_snippet() -> None:
    runtime = Runtime(
        actions=[echo, assert_false],  # type: ignore[arg-type]
        config=TaskConfig(),
    )
    runtime.state.step_count += 1
    success, _ = runtime.run(
        code_snippets=["assert False"],
        tool_calls=[],
    )
    assert not success


def test_runtime_run_with_good_instructions() -> None:
    runtime = Runtime(
        actions=[echo, assert_false],  # type: ignore[arg-type]
        config=TaskConfig(),
    )
    success, _ = runtime.run(
        code_snippets=["new_var = str(10)"],
        tool_calls=[
            AIToolCall(
                call_id="blah",
                name="echo",
                returned_arguments={"text": "<<var:new_var>>"},
            ),
        ],
    )
    assert success
    # We need to increment the step count because we call the
    # run_json_instruction method directly
    runtime.state.step_count += 1
    success, response = runtime.run_json_instruction(
        "echo",
        {"text": "<<var:str_0>>"},
    )
    assert response == ToolResponseAIMessage(
        tool_name="echo",
        content={
            "success": True,
            "modified_variables": [
                {"name": "bool_1", "value": "True"},
                {"name": "str_1", "value": "'10'"},
            ],
        },
        tool_call_id=None,
        role="tool",
        for_computer_use=False,
        success=True,
        modified_variables=["bool_1", "str_1"],
    )
    assert success
    assert runtime.state.variables == OrderedDict(
        [
            (
                "new_var",
                RuntimeVariable(
                    "new_var", "10", imported=False, initial_step=1
                ),
            ),
            (
                "bool_0",
                RuntimeVariable(
                    "bool_0", value=True, imported=False, initial_step=1
                ),
            ),
            (
                "str_0",
                RuntimeVariable("str_0", "10", imported=False, initial_step=1),
            ),
            (
                "bool_1",
                RuntimeVariable(
                    "bool_1", value=True, imported=False, initial_step=2
                ),
            ),
            (
                "str_1",
                RuntimeVariable("str_1", "10", imported=False, initial_step=2),
            ),
        ]
    )
    assert runtime.compatible_variables_matrix == {
        "echo$text": {"new_var", "str_0"}
    }
    assert runtime.action_availability.always == ["echo", "assert_false"]
    assert runtime.action_availability.sometimes == []
    assert runtime.action_availability.now == ["echo", "assert_false"]
    assert runtime.action_availability.not_now == []


def test_runtime_execute_action_with_wrong_name_parameter() -> None:
    runtime = Runtime(actions=[], config=TaskConfig())
    with pytest.raises(
        AvailableActionNotFoundError,
        match="Action echo_with_none_args not found in available actions",
    ):
        _ = runtime.execute_action(
            "echo_with_none_args",
            {"text": None, "text_or_none": None},
        )


def test_runtime_execute_python_code_defining_a_new_variable() -> None:
    runtime = Runtime(actions=[], config=TaskConfig())
    success = runtime.run_code_instruction("new_var = 10")
    assert success
    assert runtime.state.variables == OrderedDict(
        [
            (
                "new_var",
                RuntimeVariable("new_var", 10, imported=False, initial_step=0),
            )
        ]
    )


def test_runtime_execute_python_code_defining_updating_variable() -> None:
    runtime = Runtime(actions=[], config=TaskConfig())
    success = runtime.run_code_instruction("new_var = 10")
    var = RuntimeVariable("new_var", 10, imported=False, initial_step=0)
    assert success
    assert runtime.state.variables == OrderedDict({var.name: var})
    assert var.value_repr_history == [(0, ("10", None))]

    runtime.state.step_count += 1
    success = runtime.run_code_instruction("new_var = 20")
    assert success
    success = var.update(20, step=runtime.state.step_count)
    assert success
    assert runtime.state.variables == OrderedDict({var.name: var})
    assert var.value_repr_history == [(0, ("10", None)), (1, ("20", None))]


################################################################################
# COMPLEX INSTRUCTIONS TESTS
################################################################################


def test_runtime_process_json_with_assigned_return_variables() -> None:
    runtime = Runtime(actions=[echo_with_none_args], config=TaskConfig())
    success = runtime.run_code_instruction("new_var = 10")
    assert success
    assert runtime.state.variables == OrderedDict(
        [
            (
                "new_var",
                RuntimeVariable("new_var", 10, imported=False, initial_step=0),
            )
        ]
    )

    # Now let's add the instruction to the state with a return variable
    runtime.state.step_count += 1
    instruction_arguments, action_arguments = (
        runtime.process_json_instruction_arguments(
            "echo_with_none_args",
            arguments={
                "text": None,
                "text_or_none": None,
                "return": "str_0",
            },
        )
    )
    assert instruction_arguments == {
        "text_or_none": None,
        "return": "str_0",
    }
    assert action_arguments == {
        "text_or_none": None,
    }
    success, response = runtime.run_json_instruction(
        "echo_with_none_args",
        arguments={
            "text": None,
            "text_or_none": None,
            "return": "str_0",
        },
    )
    assert response == ToolResponseAIMessage(
        tool_name="echo_with_none_args",
        content={
            "success": True,
            "modified_variables": [{"name": "str_0", "value": "'hola None'"}],
        },
        tool_call_id=None,
        role="tool",
        for_computer_use=False,
        success=True,
        modified_variables=["str_0"],
    )
    assert success
    assert runtime.state.variables == OrderedDict(
        [
            (
                "new_var",
                RuntimeVariable("new_var", 10, imported=False, initial_step=0),
            ),
            (
                "str_0",
                RuntimeVariable(
                    "str_0", "hola None", imported=False, initial_step=1
                ),
            ),
        ]
    )
    assert runtime.state.code() == (
        "# Step 0\n"
        "new_var = 10\n"
        "# Step 1\n"
        "str_0: str = echo_with_none_args(text_or_none=None)"
    )

    # Now let's do the same for an existing variable
    runtime.state.step_count += 1
    success, response = runtime.run_json_instruction(
        "echo_with_none_args",
        arguments={
            "text": None,
            "text_or_none": None,
            "return": "str_0",
        },
    )
    assert response == ToolResponseAIMessage(
        tool_name="echo_with_none_args",
        content={
            "success": True,
            "modified_variables": [{"name": "str_0", "value": "'hola None'"}],
        },
        tool_call_id=None,
        role="tool",
        for_computer_use=False,
        success=True,
        modified_variables=["str_0"],
    )
    assert success
    assert runtime.state.variables.keys() == {"new_var", "str_0"}

    # Now let's add the instruction to the state with a return variable list
    runtime.state.step_count += 1
    success, response = runtime.run_json_instruction(
        "echo_with_none_args",
        arguments={
            "text": None,
            "text_or_none": None,
            "return": ["str_0"],
        },
    )
    assert response == ToolResponseAIMessage(
        tool_name="echo_with_none_args",
        content={
            "success": True,
            "modified_variables": [{"name": "str_0", "value": "'hola None'"}],
        },
        tool_call_id=None,
        role="tool",
        for_computer_use=False,
        success=True,
        modified_variables=["str_0"],
    )
    assert success
    assert runtime.state.variables.keys() == {"new_var", "str_0"}
    assert runtime.state.code() == (
        "# Step 0\n"
        "new_var = 10\n"
        "# Step 1\n"
        "str_0: str = echo_with_none_args(text_or_none=None)\n"
        "# Step 2\n"
        "str_0: str = echo_with_none_args(text_or_none=None)\n"
        "# Step 3\n"
        "str_0: str = echo_with_none_args(text_or_none=None)"
    )

    # Now let's add the instruction to the state with a return variable list
    # that is incompatible with the action
    # This should create a new variable automatically
    runtime.state.step_count += 1
    success, response = runtime.run_json_instruction(
        "echo_with_none_args",
        arguments={
            "text": None,
            "text_or_none": None,
            "return": ["str_2", "str_30"],
        },
    )
    assert success
    assert runtime.state.code() == (
        "# Step 0\n"
        "new_var = 10\n"
        "# Step 1\n"
        "str_0: str = echo_with_none_args(text_or_none=None)\n"
        "# Step 2\n"
        "str_0: str = echo_with_none_args(text_or_none=None)\n"
        "# Step 3\n"
        "str_0: str = echo_with_none_args(text_or_none=None)\n"
        "# Step 4\n"
        "str_1: str = echo_with_none_args(text_or_none=None)"
    )

    # Now let's add an instruction with a nonsensical return variable
    runtime.state.step_count += 1
    success, response = runtime.run_json_instruction(
        "echo_with_none_args",
        arguments={"text": None, "text_or_none": None, "return": "999999"},
    )
    assert success
    assert runtime.state.variables.keys() == {
        "new_var",
        "str_0",
        "str_1",
        "str_2",
    }
    assert runtime.state.code() == (
        "# Step 0\n"
        "new_var = 10\n"
        "# Step 1\n"
        "str_0: str = echo_with_none_args(text_or_none=None)\n"
        "# Step 2\n"
        "str_0: str = echo_with_none_args(text_or_none=None)\n"
        "# Step 3\n"
        "str_0: str = echo_with_none_args(text_or_none=None)\n"
        "# Step 4\n"
        "str_1: str = echo_with_none_args(text_or_none=None)\n"
        "# Step 5\n"
        "str_2: str = echo_with_none_args(text_or_none=None)"
    )


def test_termination_return_line_drops_success_flag() -> None:
    """The terminate `success` flag must not leak into the recipe `return`.

    Regression: the terminate return snippet was built from *all* arguments,
    leaking `success=True` as `return list_0, True` in the generated recipe.
    Only the result value(s) -- never the `success` / `return` control args --
    may appear in the return.
    """
    list_0 = RuntimeVariable(name="list_0", value=[1, 2, 3])
    line = Runtime._termination_return_line({"result": list_0, "success": True})
    assert line == "return list_0"
    assert ", True" not in line


def test_termination_return_line_multiple_results_no_success() -> None:
    """Multiple result values survive; only control args are stripped."""
    a = RuntimeVariable(name="a", value=1)
    b = RuntimeVariable(name="b", value=2)
    line = Runtime._termination_return_line(
        {"first": a, "second": b, "success": True, "return": "a"}
    )
    assert line == "return a, b"


def test_termination_return_line_only_success() -> None:
    """A terminate with no output value returns nothing."""
    assert Runtime._termination_return_line({"success": True}) == "return"
