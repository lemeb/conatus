"""Tests for the Runtime tool response generation."""

from typing import Literal

from conatus.runtime.instruction import RuntimeJSONInstruction
from conatus.runtime.runtime import Runtime
from conatus.runtime.variable import RuntimeVariable


def test_generate_tool_response_content_with_stdout_stderr() -> None:
    """Test that stdout and stderr are properly included in the response."""
    # Create a runtime instance
    runtime = Runtime()

    # Create a JSON instruction with stdout and stderr
    json_instruction = RuntimeJSONInstruction(
        action_name="test_action",
        arguments={},
        returns=[],
        execution_successful=True,
        stdout_output="Hello from stdout",
        stderr_output="Error from stderr",
    )

    # Generate the response content
    response_content = runtime.generate_tool_response_content(
        json_instruction=json_instruction,
        modified_variables=[],
        for_computer_use=False,
    )

    # Verify the response content
    assert response_content == {
        "success": True,
        "stdout": "Hello from stdout",
        "stderr": "Error from stderr",
    }


def test_generate_tool_response_content_without_stdout_stderr() -> None:
    """Test that stdout and stderr are not included when empty."""
    # Create a runtime instance
    runtime = Runtime()

    # Create a JSON instruction without stdout and stderr
    json_instruction = RuntimeJSONInstruction(
        action_name="test_action",
        arguments={},
        returns=[],
        execution_successful=True,
    )

    # Generate the response content
    response_content = runtime.generate_tool_response_content(
        json_instruction=json_instruction,
        modified_variables=[],
        for_computer_use=False,
    )

    # Verify the response content
    assert response_content == {
        "success": True,
    }


def test_generate_tool_response_content_with_modified_variables() -> None:
    """Test that modified variables are properly included in the response."""
    # Create a runtime instance
    runtime = Runtime()

    # Add a variable to the runtime
    var = RuntimeVariable(name="test_var", value="test_value")
    runtime.state.variables["test_var"] = var

    # Create a JSON instruction
    json_instruction = RuntimeJSONInstruction(
        action_name="test_action",
        arguments={},
        returns=[],
        execution_successful=True,
    )

    # Generate the response content with modified variables
    response_content = runtime.generate_tool_response_content(
        json_instruction=json_instruction,
        modified_variables=["test_var"],
        for_computer_use=False,
    )

    # Verify the response content
    assert response_content == {
        "success": True,
        "modified_variables": [
            {
                "name": "test_var",
                "value": "'test_value'",  # repr of the value
            }
        ],
    }


def test_generate_tool_response_content_with_hide_variables() -> None:
    """Test that variables are hidden when hide_variables_from_ai is True."""
    # Create a runtime instance with hide_variables_from_ai=True
    runtime = Runtime(hide_variables_from_ai=True)

    # Add a variable to the runtime
    var = RuntimeVariable(name="test_var", value="test_value")
    runtime.state.variables["test_var"] = var

    # Create a JSON instruction with a return value
    json_instruction = RuntimeJSONInstruction(
        action_name="test_action",
        arguments={},
        returns=[("test_var", str)],
        execution_successful=True,
    )

    # Generate the response content
    response_content = runtime.generate_tool_response_content(
        json_instruction=json_instruction,
        modified_variables=["test_var"],
        for_computer_use=False,
    )

    # Verify the response content
    assert response_content == {
        "success": True,
        "result": "test_value",
    }


def test_classic_tool_response_content_with_non_json_serializable() -> None:
    """Test that non-JSON-serializable values are handled correctly."""
    # Create a runtime instance with hide_variables_from_ai=True
    runtime = Runtime(hide_variables_from_ai=True)

    # Create a non-JSON-serializable value (a function)
    def test_func() -> Literal["test"]:
        return "test"  # pragma: no cover

    # Add the variable to the runtime
    var = RuntimeVariable(name="test_var", value=test_func)
    runtime.state.variables["test_var"] = var

    # Create a JSON instruction with a return value
    json_instruction = RuntimeJSONInstruction(
        action_name="test_action",
        arguments={},
        returns=[("test_var", type(test_func))],
        execution_successful=True,
    )

    # Generate the response content
    response_content = runtime.generate_tool_response_content(
        json_instruction=json_instruction,
        modified_variables=["test_var"],
        for_computer_use=False,
    )

    # Verify the response content
    assert response_content["success"] is True
    result = response_content["result"]
    assert isinstance(result, str)
    assert (
        "test_classic_tool_response_content_with_non_json_serializable.<locals>.test_func"
        in result
    )
