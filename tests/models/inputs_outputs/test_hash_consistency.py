"""Testing the hash consistency of the inputs and outputs."""

import json
from copy import deepcopy

import pytest

from conatus.actions.decorators import action
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from conatus.models.inputs_outputs.content_parts import (
    UserAIMessageContentPart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, AIToolSpecification
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
    CUDrag,
    CUKeypress,
    CUKeypressHold,
)
from conatus.models.open_ai.cc_conversion import (
    OpenAIChatCompletionConverters as OAICCConverters,
)
from conatus.runtime.variable import RuntimeVariable
from tests.fixtures.mock_messages.open_ai import (
    mock_response_with_tool_calls_after_processing,
    openai_mock_response_with_tool_calls_cc,
    original_prompt,
)

###############################################################################
# HASH CONSISTENCY
###############################################################################


def test_ai_tool_call_hash_consistency_dict() -> None:
    """Test that two AIToolCall instances assembled with dict args
    produce the same hash.
    """
    call_id: str = "abc"
    name: str = "tool"
    args: dict[str, int] = {"a": 1, "b": 2}
    instance1 = AIToolCall(
        call_id=call_id,
        name=name,
        returned_arguments=str(args),
    )
    # Duplicate dict to simulate a separate assembly
    args_copy: dict[str, int] = dict(a=1, b=2)  # noqa: C408
    instance2 = AIToolCall(
        call_id=call_id,
        name=name,
        returned_arguments=str(args_copy),
    )
    assert hash(instance1) == hash(instance2)


def test_ai_tool_call_hash_consistency_str() -> None:
    """Test that two AIToolCall instances assembled with JSON string args
    produce the same hash.
    """
    call_id: str = "def"
    name: str = "tool_str"
    args: dict[str, int] = {"x": 10, "y": 20}
    args_str: str = json.dumps(args)
    instance1 = AIToolCall(
        call_id=call_id,
        name=name,
        returned_arguments=args_str,
    )
    # Assemble JSON string in another way
    args_str_copy: str = json.dumps({"x": 10, "y": 20})
    instance2 = AIToolCall(
        call_id=call_id,
        name=name,
        returned_arguments=args_str_copy,
    )
    assert hash(instance1) == hash(instance2)


@pytest.fixture
def variable() -> RuntimeVariable:
    return RuntimeVariable("x", 10)


def test_cu_drag_hash_consistency(variable: RuntimeVariable) -> None:
    """Test that two CUDrag instances assembled with equivalent lists
    produce the same hash.
    """
    points1: list[tuple[int, int]] = [(0, 0), (10, 10), (20, 20)]
    instance1 = CUDrag(
        xy=points1,
        environment="browser",
        environment_variable=variable,
        call_id=None,
    )
    # Duplicate list with new list objects but same tuples
    points2: list[tuple[int, int]] = [(0, 0), (10, 10), (20, 20)]
    instance2 = CUDrag(
        xy=points2,
        environment="browser",
        environment_variable=variable,
        call_id=None,
    )
    assert hash(instance1) == hash(instance2)


def test_cu_keypress_hash_consistency(variable: RuntimeVariable) -> None:
    """Test that two CUKeypress instances assembled with equivalent key lists
    produce the same hash.
    """
    keys1: list[str] = ["ctrl", "v"]
    instance1 = CUKeypress(
        keys=keys1,
        environment="browser",
        environment_variable=variable,
        call_id=None,
    )
    # Duplicate key list
    keys2: list[str] = ["ctrl", "v"]
    instance2 = CUKeypress(
        keys=keys2,
        environment="browser",
        environment_variable=variable,
        call_id=None,
    )
    assert hash(instance1) == hash(instance2)


def test_cu_keypress_hold_hash_consistency(variable: RuntimeVariable) -> None:
    """Test that two CUKeypressHold instances assembled with equivalent keys
    and duration produce the same hash.
    """
    keys1: list[str] = ["shift", "z"]
    duration: int = 7
    instance1 = CUKeypressHold(
        keys=keys1,
        duration=duration,
        environment="browser",
        environment_variable=variable,
        call_id=None,
    )
    # Duplicate keys list with same duration
    keys2: list[str] = ["shift", "z"]
    instance2 = CUKeypressHold(
        keys=keys2,
        duration=duration,
        environment="browser",
        environment_variable=variable,
        call_id=None,
    )
    assert hash(instance1) == hash(instance2)


def test_hash_user_ai_message() -> None:
    """Test that two UserAIMessage instances assembled with equivalent content
    produce the same hash.
    """
    content1: list[UserAIMessageContentPart] = [
        UserAIMessageContentTextPart(text="Hello, world!"),
    ]
    instance1 = UserAIMessage(content=content1)
    # Duplicate content with new list objects but same tuples
    content2: list[UserAIMessageContentPart] = [
        UserAIMessageContentTextPart(text="Hello, world!"),
    ]
    instance2 = UserAIMessage(content=content2)
    assert hash(instance1) == hash(instance2)


def test_hash_ai_prompt() -> None:
    assert hash(original_prompt) == hash(deepcopy(original_prompt))


def test_hash_ai_response() -> None:
    response = OAICCConverters.openai_response_to_ai_response(
        raw_response=openai_mock_response_with_tool_calls_cc,
        prompt=original_prompt,
    )
    assert hash(response) == hash(
        mock_response_with_tool_calls_after_processing
    )


def test_hash_ai_tool_specification() -> None:
    @action
    def mock_fn() -> None:
        """Mock function for testing."""

    tool_spec = AIToolSpecification(
        name="test_tool_spec",
        json_schema_pydantic_model=generate_pydantic_json_schema_model(
            function_info=mock_fn.function_info,
        ),
        strict_mode=True,
    )
    tool_spec2 = AIToolSpecification(
        name="test_tool_spec",
        json_schema_pydantic_model=generate_pydantic_json_schema_model(
            function_info=mock_fn.function_info,
        ),
        strict_mode=True,
    )
    assert hash(tool_spec) == hash(tool_spec2)


def test_ai_prompt_hash_consistency() -> None:
    """Test that AIPrompts with same messages and tools produce same hash."""
    # Create two identical prompts with messages
    message1 = UserAIMessage(content="Hello")
    message2 = UserAIMessage(content="World")
    prompt1 = AIPrompt(messages=[message1, message2])
    prompt2 = AIPrompt(messages=[message1, message2])
    assert hash(prompt1) == hash(prompt2)

    # Create two identical prompts with tools
    @action
    def mock_fn() -> None:
        """Mock function for testing."""

    tool_spec = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=generate_pydantic_json_schema_model(
            function_info=mock_fn.function_info,
        ),
        strict_mode=True,
    )
    prompt3 = AIPrompt(messages=[message1], tools=[tool_spec])
    prompt4 = AIPrompt(messages=[message1], tools=[tool_spec])
    assert hash(prompt3) == hash(prompt4)

    # Test different hashes for different messages
    prompt5 = AIPrompt(messages=[message1])
    assert hash(prompt1) != hash(prompt5)

    # Test different hashes for different tools
    prompt6 = AIPrompt(messages=[message1], tools=[])
    assert hash(prompt3) != hash(prompt6)
