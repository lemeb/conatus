"""Test the RuntimeInstruction class."""
# pyright: reportPrivateUsage=false

import os
from collections import OrderedDict
from typing import TYPE_CHECKING

import pandas as pd
import pytest

from conatus.actions.decorators import action
from conatus.agents import Agent
from conatus.agents.default import StrictlyTypedAgent
from conatus.runtime.instruction import (
    RuntimeJSONInstruction,
    RuntimePythonInstruction,
)
from conatus.runtime.runtime import Runtime
from conatus.runtime.state import RuntimeStateStep
from conatus.runtime.variable import RuntimeVariable
from conatus.tasks.config import ConsolidatedTaskConfig, TaskConfig

if TYPE_CHECKING:
    from conatus.utils.common_types import JSONType

os.environ["OPENAI_API_KEY"] = "fake"


def simple_callable(  # type: ignore[empty-body] # pragma: no cover
    arg0: int,  # pyright: ignore[reportUnusedParameter]
    arg1: str,  # pyright: ignore[reportUnusedParameter]
) -> tuple[int, str]: ...


def test_agent_instruction_python_call() -> None:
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


def test_agent_step_python_call() -> None:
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


@pytest.fixture
def simplest_agent() -> Agent:
    return StrictlyTypedAgent(
        task="task",
        actions=[action(simple_callable)],
    )


def test_agent_add_result(simplest_agent: Agent) -> None:
    agent = simplest_agent
    value = 10
    _ = agent._initialize_run()
    _ = agent.state.add_result(value)
    assert agent.state.variables.keys() == {"int_0"}
    assert agent.state.variables["int_0"].value == value
    assert agent.state.variables["int_0"].name == "int_0"
    assert agent.state.variables["int_0"].type_hint is int
    assert agent.state.variables["int_0"].imported is False
    assert agent.state.variables["int_0"].value_repr_history == [(0, "10")]
    second_value = 1000
    _ = agent.state.add_result(second_value)
    assert agent.state.variables.keys() == {"int_0", "int_1"}
    assert agent.state.variables["int_1"].value == second_value
    assert agent.state.variables["int_1"].name == "int_1"
    assert agent.state.variables["int_1"].type_hint is int
    assert agent.state.variables["int_1"].imported is False
    assert agent.state.variables["int_1"].value_repr_history == [(0, "1000")]


def test_agent_add_json_instruction(simplest_agent: Agent) -> None:
    agent = simplest_agent
    _ = agent._initialize_run()
    agent.last_run.increment_step()
    agent.state.add_instruction(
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
    assert len(agent.state.steps[0].instructions) == 0
    json_instruction_1 = agent.state.steps[1].instructions[0]
    assert isinstance(json_instruction_1, RuntimeJSONInstruction)
    assert json_instruction_1.action_name == "simple_callable"
    assert json_instruction_1.arguments == {
        "arg0": "10",
        "arg1": '"hello"',
    }


def test_agent_add_json_instruction_with_bool_args_and_print_as_python_call(
    simplest_agent: Agent,
) -> None:
    agent = simplest_agent
    _ = agent._initialize_run()
    agent.last_run.increment_step()
    agent.state.add_instruction(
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

    assert len(agent.state.steps[0].instructions) == 0
    json_instruction_1 = agent.state.steps[1].instructions[0]
    assert isinstance(json_instruction_1, RuntimeJSONInstruction)
    assert json_instruction_1.action_name == "another_callable_with_bool_args"
    assert json_instruction_1.arguments == {
        "arg0": True,
        "arg1": False,
    }

    assert agent.state.code() == (
        "# Step 0 -- No variables imported\n"
        "\n"
        "# Step 1\n"
        "result0: int\n"
        "result1: str\n"
        "result0, result1 = another_callable_with_bool_args("
        "arg0=True, arg1=False)"
    )


def test_agent_no_instructions(simplest_agent: Agent) -> None:
    agent = simplest_agent
    _ = agent._initialize_run()
    assert agent.state.last_step == RuntimeStateStep(
        instructions=[],
        step_number=0,
    )
    agent.last_run.increment_step()
    assert agent.state.last_step == RuntimeStateStep(
        instructions=[],
        step_number=1,
    )


def test_agent_add_json_instruction_and_get_last_step(
    simplest_agent: Agent,
) -> None:
    agent = simplest_agent
    _ = agent._initialize_run()
    agent.last_run.increment_step()
    agent.state.add_instruction(
        RuntimeJSONInstruction(
            action_name="simple_callable",
            arguments={"arg0": "10", "arg1": '"hello"'},
            returns=[("result0", int), ("result1", str)],
            execution_successful=True,
        )
    )
    agent.state.add_instruction(
        RuntimeJSONInstruction(
            action_name="more_complex_callable",
            arguments={"my_arg": "1000", "my_other_arg": '"hello!!"'},
            returns=[("int_0", int), ("str_1", str)],
        )
    )
    assert agent.state.last_step == RuntimeStateStep(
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
    assert agent.state.code(include_failed=True) == (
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


def test_agent_add_python_instruction() -> None:
    agent = StrictlyTypedAgent(
        task="task",
        actions=[action(simple_callable)],
    )
    _ = agent._initialize_run()
    agent.last_run.increment_step()
    agent.state.add_python_instruction(
        "print('hello')",
    )
    assert agent.state.last_step.instructions[0].code() == "print('hello')"
    assert isinstance(
        agent.state.last_step.instructions[0], RuntimePythonInstruction
    )
    assert agent.state.last_step.instructions[0].snippet == "print('hello')"
    assert agent.state.last_step.step_number == 1


def test_agent_add_generic_instruction() -> None:
    agent = StrictlyTypedAgent(
        task="task",
        actions=[action(simple_callable)],
    )
    _ = agent._initialize_run()
    agent.last_run.increment_step()
    json_instruction = RuntimeJSONInstruction(
        action_name="simple_callable",
        arguments={"arg0": "10", "arg1": '"hello"'},
        returns=[("result0", int), ("result1", str)],
        execution_successful=True,
    )
    agent.state.add_instruction(json_instruction)
    python_instruction = RuntimePythonInstruction("print('hello')")
    python_instruction.execution_successful = True
    agent.state.add_instruction(python_instruction)
    assert agent.state.last_step == RuntimeStateStep(
        instructions=[json_instruction, python_instruction],
        step_number=1,
    )
    assert agent.state.code() == (
        "# Step 0 -- No variables imported\n"
        "\n"
        "# Step 1\n"
        "result0: int\n"
        "result1: str\n"
        "result0, result1 = simple_callable(arg0='10', "
        "arg1='\"hello\"')\n"
        "print('hello')"
    )


def test_agent_add_instruction_with_imports() -> None:
    agent = StrictlyTypedAgent(
        task="task",
        actions=[action(simple_callable)],
        starting_variables={
            "df": pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]}),
            "value": 10,
        },
    )
    _ = agent._initialize_run()
    agent.last_run.increment_step()
    json_instruction = RuntimeJSONInstruction(
        action_name="simple_callable",
        arguments={"arg0": "10", "arg1": '"hello"'},
        returns=[("result0", int), ("result1", str)],
        execution_successful=True,
    )
    agent.state.add_instruction(json_instruction)
    json_instruction2 = RuntimeJSONInstruction(
        action_name="simple_callable_one_result",
        arguments={"arg0": "10", "arg1": '"hello"'},
        returns=[("result2", pd.DataFrame)],
        execution_successful=True,
    )
    agent.state.add_instruction(json_instruction2)
    python_instruction = RuntimePythonInstruction("print('hello')")
    python_instruction.execution_successful = True
    agent.state.add_instruction(python_instruction)
    assert agent.state.last_step == RuntimeStateStep(
        instructions=[json_instruction, json_instruction2, python_instruction],
        step_number=1,
    )
    assert agent.state.code() == (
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


def test_agent_add_instruction_with_variables_passed_at_runtime() -> None:
    # NOTE: As you can see, what we get in the code at the end of this
    # is not the type hint but the actual type. This will be corrected
    # in the future.
    agent = StrictlyTypedAgent(
        task="task",
        actions=[action(simple_callable)],
        inputs={"df": pd.DataFrame, "dict_str": OrderedDict[str, str]},
    )
    _ = agent._initialize_run(
        df=pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]}),
        dict_str=OrderedDict([("a", "1"), ("b", "2")]),
    )
    agent.last_run.increment_step()
    json_instruction = RuntimeJSONInstruction(
        action_name="simple_callable",
        arguments={"arg0": "10", "arg1": '"hello"'},
        returns=[("result0", int), ("result1", str)],
        execution_successful=True,
    )
    agent.state.add_instruction(json_instruction)
    python_instruction = RuntimePythonInstruction("print('hello')")
    python_instruction.execution_successful = True
    agent.state.add_instruction(python_instruction)
    assert agent.state.last_step == RuntimeStateStep(
        instructions=[json_instruction, python_instruction],
        step_number=1,
    )
    assert agent.state.code() == (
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


def test_json_instruction_no_args_no_returns_code() -> None:
    json_instruction = RuntimeJSONInstruction(
        action_name="new_callable", arguments={}, returns=[]
    )
    assert json_instruction.code() == "_ = new_callable()"


def test_json_instruction_with_runtimevariable_arg() -> None:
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


def test_runtime_can_be_instantiated_with_task_config() -> None:
    task_config = TaskConfig({"preferred_model": "openai:gpt-4o"})
    runtime = Runtime(config=task_config, actions=[])
    assert runtime.config == ConsolidatedTaskConfig(
        user_provided_config=task_config
    )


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


def test_runtime_code_is_correct_even_with_failed_instructions() -> None:
    runtime: Runtime = Runtime(
        actions=[multiply_all_values_by_2, two_as_string_or_int],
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
        success = runtime.run_json_instruction(action_name, arguments)
        assert success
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


@action
def echo(text: str) -> str:
    """Echo the text.

    Args:
        text: The text to echo.

    Returns:
        The text.
    """
    return text


def test_runtime_wrong_var_or_ref_in_json_instruction() -> None:
    runtime = Runtime(actions=[echo], config=TaskConfig())
    instruction = RuntimeJSONInstruction(
        action_name="echo",
        arguments={"text": "<<var:df>>"},
        returns=[],
    )
    runtime.state.step_count += 1
    runtime.state.add_instruction(instruction)
    success = runtime.run_json_instruction("echo", {"text": "<<var:df>>"})
    assert success

    new_var = (
        "str_0",
        RuntimeVariable(
            name="str_0",
            type_hint=str,
            value="<<var:df>>",
            imported=False,
            initial_step=1,
        ),
    )
    assert runtime.state.variables == OrderedDict([new_var])
    assert runtime.state.variables["str_0"].value_repr_history == [
        (1, "'<<var:df>>'")
    ]
