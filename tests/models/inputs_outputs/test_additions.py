"""Testing the additions of incomplete messages."""


# Fine to use the __radd__ operator here
# ruff: noqa: PLC2801
# Fine to use _check_if_right_side_message_is_a_continuation here
# pyright: reportPrivateUsage=false

import pytest

from conatus.models.inputs_outputs.common import (
    merge_str_none_args as merge_str_none,
)
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentRefusalPart,
    IncompleteAssistantAIMessageContentReasoningPart,
    IncompleteAssistantAIMessageContentRefusalPart,
    IncompleteAssistantAIMessageContentTextPart,
    IncompleteAssistantAIMessageContentToolCallPart,
)
from conatus.models.inputs_outputs.messages import (
    IncompleteAssistantAIMessage,
)
from conatus.models.inputs_outputs.tool_calls import (
    IncompleteAIToolCall,
)
from conatus.models.inputs_outputs.usage import CompletionUsage

###############################################################################
# TOOL CALLS
###############################################################################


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


def test_incomplete_tool_call_add() -> None:
    """Test the IncompleteAIToolCall add."""
    tool_call0 = IncompleteAIToolCall(
        index=0, name="fn_na_", returned_arguments=None
    )
    tool_call1 = IncompleteAIToolCall(
        index=1, name="fn_na", returned_arguments="args"
    )
    tool_call2 = IncompleteAIToolCall(
        index=0, name="me", returned_arguments="{arg:"
    )

    # Check that the addition works properly if the index is the same
    assert tool_call0 + tool_call2 == IncompleteAIToolCall(
        index=0, name="fn_na_me", returned_arguments="{arg:"
    )

    # Check that the calculation fails silently if the index is different
    assert tool_call0 + tool_call1 == IncompleteAIToolCall(
        index=0, name="fn_na_fn_na", returned_arguments="args"
    )

    assert tool_call0 + None == tool_call0
    assert None + tool_call0 == tool_call0


###############################################################################
# COMPLETION USAGE
###############################################################################


def test_addable_completion_usage() -> None:
    """Test the addable completion usage."""
    usage0 = CompletionUsage(
        prompt_tokens=10,
        completion_tokens=20,
        total_tokens=30,
        extra_fields={"extra_field_0": 1},
    )
    usage1 = CompletionUsage(
        prompt_tokens=10,
        completion_tokens=20,
        total_tokens=30,
        extra_fields={"extra_field_1": 2, "extra_field_0": 3},
    )
    usage2 = CompletionUsage(
        prompt_tokens=10,
        completion_tokens=20,
        total_tokens=30,
        extra_fields={"extra_field_2": 10},
    )
    usage3: CompletionUsage = CompletionUsage(
        prompt_tokens=0,
        completion_tokens=0,
        total_tokens=0,
        extra_fields={"extra_field_2": None},
    )
    usage4: CompletionUsage = CompletionUsage(
        prompt_tokens=0,
        completion_tokens=0,
        total_tokens=0,
        extra_fields={"extra_field_2": 10},
    )
    usage5: CompletionUsage = CompletionUsage(
        prompt_tokens=0,
        completion_tokens=0,
        total_tokens=0,
    )
    assert (
        usage0 + usage1 + usage2 + usage3 + usage4 + usage5
        == CompletionUsage(
            prompt_tokens=30,
            completion_tokens=60,
            total_tokens=90,
            extra_fields={
                "extra_field_0": 4,
                "extra_field_1": 2,
                "extra_field_2": 20,
            },
        )
    )

    assert usage0 + None == usage0
    assert usage0 + usage1 == usage1.__radd__(usage0)


def test_completion_usage_add() -> None:
    """Test the completion usage add."""
    usage0 = CompletionUsage(
        prompt_tokens=10,
        completion_tokens=20,
        total_tokens=30,
    )
    usage1 = CompletionUsage(
        prompt_tokens=10,
        completion_tokens=20,
        total_tokens=30,
    )
    assert usage0 + usage1 == CompletionUsage(
        prompt_tokens=20,
        completion_tokens=40,
        total_tokens=60,
    )
    assert usage1 + None == usage1
    assert None + usage1 == usage1


###############################################################################
# INCOMPLETE AI MESSAGE CONTENT PARTS
###############################################################################


def test_incomplete_ai_msg_content_text_part_add() -> None:
    """Test the IncompleteAssistantAIMessageContentTextPart add."""
    text_part0 = IncompleteAssistantAIMessageContentTextPart(text="hello")
    text_part1 = IncompleteAssistantAIMessageContentTextPart(text="world")
    text_part2 = IncompleteAssistantAIMessageContentTextPart(text="!")
    test_part3 = IncompleteAssistantAIMessageContentTextPart(text=None)
    assert (
        text_part0 + text_part1 + text_part2 + test_part3
        == IncompleteAssistantAIMessageContentTextPart(text="helloworld!")
    )
    assert (
        text_part0 + text_part1 + test_part3 + text_part2
        == IncompleteAssistantAIMessageContentTextPart(text="helloworld!")
    )
    assert text_part0 + None == text_part0
    assert None + text_part0 == text_part0
    assert test_part3 + None == test_part3
    assert None + test_part3 == test_part3


def test_incomplete_ai_msg_content_tool_call_part_add() -> None:
    """Test the IncompleteAssistantAIMessageContentToolCallPart add."""
    tool_call0 = IncompleteAIToolCall(
        index=0, name="fn_na_", returned_arguments=None
    )
    tool_call1 = IncompleteAIToolCall(
        index=1, name="fn_na", returned_arguments="args"
    )
    tool_call2 = IncompleteAIToolCall(
        index=0, name="me", returned_arguments="{arg:"
    )
    content_part0 = IncompleteAssistantAIMessageContentToolCallPart(
        tool_call=tool_call0
    )
    content_part1 = IncompleteAssistantAIMessageContentToolCallPart(
        tool_call=tool_call1
    )
    content_part2 = IncompleteAssistantAIMessageContentToolCallPart(
        tool_call=tool_call2
    )
    assert (
        content_part0 + content_part2
        == IncompleteAssistantAIMessageContentToolCallPart(
            tool_call=IncompleteAIToolCall(
                index=0, name="fn_na_me", returned_arguments="{arg:"
            )
        )
    )
    assert (
        content_part0 + content_part1
        == IncompleteAssistantAIMessageContentToolCallPart(
            tool_call=IncompleteAIToolCall(
                index=0, name="fn_na_fn_na", returned_arguments="args"
            )
        )
    )
    assert content_part0 + None == content_part0
    assert None + content_part0 == content_part0


def test_incomplete_ai_msg_content_refusal_part_add() -> None:
    """Test the IncompleteAssistantAIMessageContentRefusalPart add."""
    refusal0 = IncompleteAssistantAIMessageContentRefusalPart(
        refusal="i respectfully decline"
    )
    refusal1 = IncompleteAssistantAIMessageContentRefusalPart(
        refusal=" to answer that question"
    )
    assert (
        refusal0 + refusal1
        == IncompleteAssistantAIMessageContentRefusalPart(
            refusal="i respectfully decline to answer that question"
        )
    )
    assert refusal0.complete() == AssistantAIMessageContentRefusalPart(
        refusal="i respectfully decline"
    )
    assert refusal0 + None == refusal0
    assert None + refusal0 == refusal0


def test_incomplete_ai_msg_content_reasoning_part_add() -> None:
    """Test the addition of incomplete reasoning parts."""
    # Test basic addition
    part1 = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="First part of reasoning",
        uid="123",
        is_redacted=False,
        model_name="model1",
    )
    part2 = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="Second part of reasoning",
        uid="123",
        is_redacted=False,
    )
    result = part1 + part2
    assert result.reasoning == "First part of reasoningSecond part of reasoning"
    assert result.uid == "123"  # Takes right uid
    assert result.is_redacted is False  # Takes left is_redacted
    assert result.model_name == "model1"  # Takes right model_name

    # Test with None
    assert part1 + None == part1
    assert None + part1 == part1


def test_incomplete_ai_msg_content_reasoning_part_index_comparison() -> None:
    """Test that reasoning parts with different indices raise ValueError."""
    part1 = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="First part",
        index=1,
    )
    part2 = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="Second part",
        index=2,
    )

    with pytest.raises(ValueError, match="Index mismatch: 1 != 2"):
        _ = part1 + part2


def test_incomplete_ai_msg_content_reasoning_part_none_index() -> None:
    """Test that reasoning parts with None indices can be added."""
    part1 = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="First part",
        index=None,
    )
    part2 = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="Second part",
        index=None,
    )

    result = part1 + part2
    assert result.reasoning == "First partSecond part"
    assert result.index is None


def test_incomplete_ai_msg_content_reasoning_part_mixed_index() -> None:
    """Test that reasoning parts with one None index can be added."""
    part1 = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="First part",
        index=1,
    )
    part2 = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="Second part",
        index=None,
    )

    result = part1 + part2
    assert result.reasoning == "First partSecond part"
    assert result.index == 1


###############################################################################
# MERGE STR NONE
###############################################################################


def test_merge_str_none() -> None:
    """Test the merge_str_none method."""
    assert merge_str_none(left="hello", right=None) == "hello"
    assert merge_str_none(left=None, right="world") == "world"
    assert merge_str_none(left=None, right=None) is None
    assert merge_str_none(left="hello", right="world") == "helloworld"


###############################################################################
# CHECK IF RHS MESSAGE IS A CONTINUATION
###############################################################################


def test_check_if_rhs_message_is_continuation_reasoning_none_indices() -> None:
    """Test reasoning parts with None indices are considered continuations."""
    left_part = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="First part",
        index=None,
    )
    right_part = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="Second part",
        index=None,
    )

    assert IncompleteAssistantAIMessage._check_if_right_side_message_is_a_continuation(  # noqa: E501
        left_part, right_part
    )


def test_check_if_rhs_message_is_continuation_reasoning_mixed_indices() -> None:
    """Test reasoning parts with one None index are considered continuations."""
    left_part = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="First part",
        index=1,
    )
    right_part = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="Second part",
        index=None,
    )

    assert IncompleteAssistantAIMessage._check_if_right_side_message_is_a_continuation(  # noqa: E501
        left_part, right_part
    )


def test_check_if_rhs_message_is_continuation_reasoning_same_indices() -> None:
    """Test reasoning parts with same indices are considered continuations."""
    left_part = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="First part",
        index=1,
    )
    right_part = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="Second part",
        index=1,
    )

    assert IncompleteAssistantAIMessage._check_if_right_side_message_is_a_continuation(  # noqa: E501
        left_part, right_part
    )


def test_check_if_rhs_message_is_continuation_reasoning_different_indices() -> (
    None
):
    """Test reasoning parts with different indices are not continuations."""
    left_part = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="First part",
        index=1,
    )
    right_part = IncompleteAssistantAIMessageContentReasoningPart(
        reasoning="Second part",
        index=2,
    )

    assert not (
        IncompleteAssistantAIMessage._check_if_right_side_message_is_a_continuation(
            left_part, right_part
        )
    )
