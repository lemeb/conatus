"""Test the inputs and outputs of the models."""

import json
from copy import deepcopy

import pytest

from conatus.models.inputs_outputs.content_parts import (
    IncompleteAssistantAIMessageContentToolCallPart,
    UserAIMessageContentPart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    IncompleteAssistantAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
    CUDrag,
    CUKeypress,
    CUKeypressHold,
    IncompleteAIToolCall,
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


def test_incomplete_tool_part_addition_obvious_continuation() -> None:
    """Test the addition of incomplete tool parts.

    This one is when the right-hand side has no uid or call id, so it
    should be a continuation of the left-hand side.
    """
    lhs = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    returned_arguments='{"a": 1, "b": 2, '
                ),
                uid="123",
            )
        ]
    )
    rhs = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    returned_arguments='"c": 3, "d": 4}'
                ),
            )
        ]
    )
    assert lhs + rhs == IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    returned_arguments='{"a": 1, "b": 2, "c": 3, "d": 4}'
                ),
                uid="123",
            )
        ]
    )


def test_incomplete_tool_part_addition_obvious_different_messages() -> None:
    """Test the addition of incomplete tool parts.

    This one is when the left-hand side has no uid or call id, and the
    right-hand side has a uid, so it should be a new tool call.
    """
    lhs = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    returned_arguments='{"a": 1, "b": 2, '
                ),
            )
        ]
    )
    rhs = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    call_id="010101", returned_arguments='"c": 3, "d": 4}'
                ),
                uid="456",
            )
        ]
    )
    assert lhs + rhs == IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    returned_arguments='{"a": 1, "b": 2, '
                ),
            ),
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    call_id="010101", returned_arguments='"c": 3, "d": 4}'
                ),
                uid="456",
            ),
        ]
    )


def test_incomplete_tool_part_addition_two_different_not_none_call_ids() -> (
    None
):
    """Test the addition of incomplete tool parts.

    This one is when the right-hand side has a different call id than the
    left-hand side, so it should be a new tool call.
    """
    lhs = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    call_id="123", returned_arguments='{"a": 1, "b": 2, '
                ),
            )
        ]
    )
    rhs = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    call_id="456", returned_arguments='"c": 3, "d": 4}'
                ),
            )
        ]
    )
    assert lhs + rhs == IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    call_id="123", returned_arguments='{"a": 1, "b": 2, '
                ),
            ),
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    call_id="456", returned_arguments='"c": 3, "d": 4}'
                ),
            ),
        ]
    )


def test_incomplete_tool_part_addition_lhs_has_call_id_rhs_has_uid() -> None:
    """Test the addition of incomplete tool parts.

    This one is when the left-hand side has a call id and the right-hand side
    has a uid, so it should be a new tool call.
    """
    lhs = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    call_id="123", returned_arguments='{"a": 1, "b": 2, '
                ),
            )
        ]
    )
    rhs = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    returned_arguments='"c": 3, "d": 4}'
                ),
                uid="456",
            ),
        ]
    )
    assert lhs + rhs == IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    call_id="123", returned_arguments='{"a": 1, "b": 2, '
                ),
            ),
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    returned_arguments='"c": 3, "d": 4}'
                ),
                uid="456",
            ),
        ]
    )


def test_incomplete_tool_part_addition_lhs_has_uid_rhs_has_call_id() -> None:
    """Test the addition of incomplete tool parts.

    This one should be a continuation of the left-hand side.
    """
    lhs = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    returned_arguments='{"a": 1, "b": 2, '
                ),
                uid="123",
            )
        ]
    )
    rhs = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    call_id="456", returned_arguments='"c": 3, "d": 4}'
                ),
            )
        ]
    )
    assert lhs + rhs == IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentToolCallPart(
                tool_call=IncompleteAIToolCall(
                    call_id="456",
                    returned_arguments='{"a": 1, "b": 2, "c": 3, "d": 4}',
                ),
                uid="123",
            )
        ]
    )
