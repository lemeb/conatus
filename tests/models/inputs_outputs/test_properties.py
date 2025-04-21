"""Test the properties of the inputs and outputs."""

from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentToolCallPart,
    IncompleteAssistantAIMessageContentReasoningPart,
    IncompleteAssistantAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    IncompleteAssistantAIMessage,
)
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
    CUScroll,
)
from conatus.runtime.variable import RuntimeVariable
from tests.fixtures.mock_messages.common import (
    ai_prompt_xxl,
    ai_prompt_xxl_all_text,
    ai_prompt_xxl_to_markdown,
    ai_response_xxl,
    ai_response_xxl_all_text,
    ai_response_xxl_to_markdown,
)
from tests.fixtures.mock_messages.open_ai import (
    mock_response_no_tool_calls_after_processing,
    mock_response_with_code_snippet,
    mock_response_with_tool_calls,
    mock_response_with_tool_calls_tool_responses,
    original_prompt_no_tool_calls,
)

###############################################################################
# TO MARKDOWN
###############################################################################


def test_ai_prompt_to_markdown() -> None:
    assert ai_prompt_xxl.to_markdown() == ai_prompt_xxl_to_markdown


def test_ai_response_to_markdown() -> None:
    assert ai_response_xxl.to_markdown() == ai_response_xxl_to_markdown


def test_assistant_ai_message_content_tool_call_part_to_markdown() -> None:
    """Test the to_markdown method of AssistantAIMessageContentToolCallPart."""
    # Test with AIToolCall
    tool_call = AIToolCall(
        call_id="test_call_id",
        name="test_tool",
        returned_arguments='{"arg1": "value1", "arg2": 2}',
        type="function",
    )
    tool_call_part = AssistantAIMessageContentToolCallPart(
        tool_call=tool_call,
        uid="test_uid",
    )
    expected_markdown = (
        "### Tool call\n\n"
        "Name: test_tool\n"
        'Arguments: {"arg1": "value1", "arg2": 2}\n'
        "Tool call ID: test_call_id\n"
        "UID: test_uid"
    )
    assert tool_call_part.to_markdown() == expected_markdown

    # Test with ComputerUseAction
    computer_use = CUScroll(
        environment="browser",
        environment_variable=RuntimeVariable("0", value=0),
        call_id="test_call_id",
    )
    computer_use_part = AssistantAIMessageContentToolCallPart(
        tool_call=computer_use,
        uid="test_uid",
    )
    expected_markdown = (
        "### Tool call\n\n"
        'Name: "computer_use"\n'
        "Arguments: {'start_xy': None, 'distance_xy': "
        "None, 'magnitude': None, 'direction': None, 'type': 'scroll'}\n"
        "Tool call ID: test_call_id\n"
        "UID: test_uid"
    )
    assert computer_use_part.to_markdown() == expected_markdown

    assert computer_use_part.complete() == computer_use_part


###############################################################################
# CONVERSATION HISTORY
###############################################################################


def test_new_conversation_history_with_tool_response() -> None:
    assert mock_response_with_tool_calls.new_conversation_history(
        add_tool_response_if_tool_call=True
    ) == [
        *mock_response_with_tool_calls.messages_sent,
        mock_response_with_tool_calls.message_received,
        *mock_response_with_tool_calls_tool_responses,
    ]


def test_new_conversation_history() -> None:
    assert mock_response_with_tool_calls.new_conversation_history(
        add_tool_response_if_tool_call=False
    ) == [
        *mock_response_with_tool_calls.messages_sent,
        mock_response_with_tool_calls.message_received,
    ]


def test_conversation_history() -> None:
    assert mock_response_with_tool_calls.conversation_history == [
        *mock_response_with_tool_calls.prompt.messages,
        mock_response_with_tool_calls.message_received,
    ]


###############################################################################
# CODE SNIPPETS
###############################################################################


def test_extract_code_snippets() -> None:
    response = mock_response_with_code_snippet
    code_snippets = response.code_snippets
    assert code_snippets == [
        (
            "def another_action_with_multiple_returns(x: int)"
            " -> tuple[int, str]:\n"
            "    return x, str(x)"
        ),
        ("def no_language_but_its_ok():\n    pass"),
    ]


###############################################################################
# MESSAGES SENT
###############################################################################


def test_ai_response_messages_sent_property() -> None:
    assert ai_response_xxl.messages_sent == ai_prompt_xxl.messages


###############################################################################
# SYSTEM MESSAGE
###############################################################################


def test_maybe_system_message_is_none() -> None:
    assert original_prompt_no_tool_calls.system_message_as_str is None


###############################################################################
# TOOL CALL CONTENT PARTS
###############################################################################


def test_tool_calls_content_parts_property() -> None:
    assert (
        mock_response_with_tool_calls.message_received.tool_call_content_parts
        == [
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_6TZcb",
                    name="html_find_all",
                    returned_arguments=(
                        '{"html": "<<var:test_var0>>", "class_": null, '
                        '"href": null, "id": null, "tag": null, '
                        '"attrs_pairs": null, "treat_as_regex": null}'
                    ),
                    type="function",
                )
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_qigY",
                    name="get_attributes_from_list",
                    returned_arguments=(
                        '{"elements": "<<var:test_var0>>", "attr": "href"}'
                    ),
                    type="function",
                )
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_ZsJ",
                    name="html_view_slice",
                    returned_arguments=(
                        '{"elements": "<<var:test_var0>>", "start": 0, '
                        '"end": 10}'
                    ),
                    type="function",
                )
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_Tdy32",
                    name="html_full_view",
                    returned_arguments=(
                        '{"elements": "<<var:test_var0>>", "nth_element": 0}'
                    ),
                    type="function",
                )
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_sHSt8",
                    name="terminate",
                    returned_arguments=(
                        '{"output_str_0": '
                        '"Test termination with sample '
                        'output."}'
                    ),
                    type="function",
                )
            ),
        ]
    )


###############################################################################
# TOOL CALLS
###############################################################################


def test_tool_calls_property() -> None:
    assert mock_response_with_tool_calls.tool_calls == [
        AIToolCall(
            call_id="call_6TZcb",
            name="html_find_all",
            returned_arguments=(
                '{"html": "<<var:test_var0>>", "class_": null, '
                '"href": null, "id": null, "tag": null, '
                '"attrs_pairs": null, "treat_as_regex": null}'
            ),
            type="function",
        ),
        AIToolCall(
            call_id="call_qigY",
            name="get_attributes_from_list",
            returned_arguments=(
                '{"elements": "<<var:test_var0>>", "attr": "href"}'
            ),
            type="function",
        ),
        AIToolCall(
            call_id="call_ZsJ",
            name="html_view_slice",
            returned_arguments=(
                '{"elements": "<<var:test_var0>>", "start": 0, "end": 10}'
            ),
            type="function",
        ),
        AIToolCall(
            call_id="call_Tdy32",
            name="html_full_view",
            returned_arguments=(
                '{"elements": "<<var:test_var0>>", "nth_element": 0}'
            ),
            type="function",
        ),
        AIToolCall(
            call_id="call_sHSt8",
            name="terminate",
            returned_arguments=(
                '{"output_str_0": "Test termination with sample output."}'
            ),
            type="function",
        ),
    ]
    assert (
        mock_response_with_tool_calls.tool_calls
        == mock_response_with_tool_calls.tool_call_content_parts_local_execution
    )


###############################################################################
# ALL TEXT
###############################################################################


def test_ai_prompt_all_text() -> None:
    assert ai_prompt_xxl.all_text == ai_prompt_xxl_all_text


def test_ai_response_all_text() -> None:
    assert ai_response_xxl.all_text == ai_response_xxl_all_text


def test_all_text_property() -> None:
    assert (
        mock_response_no_tool_calls_after_processing.message_received.all_text
        == "The sum of 2222 and 3828 is 6050."
    )


def test_incomplete_ai_msg_all_text_with_reasoning() -> None:
    """Test IncompleteAssistantAIMessage.all_text with reasoning parts."""
    # Test with single reasoning part
    msg1 = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentReasoningPart(
                reasoning="First reasoning",
            ),
        ],
    )
    assert msg1.all_text == "<thinking>First reasoning</thinking>\n"

    # Test with multiple reasoning parts
    msg2 = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentReasoningPart(
                reasoning="First reasoning",
            ),
            IncompleteAssistantAIMessageContentReasoningPart(
                reasoning="Second reasoning",
            ),
        ],
    )
    assert msg2.all_text == (
        "<thinking>First reasoning</thinking>\n"
        "\n<thinking>: Second reasoning</thinking>\n"
    )

    # Test with reasoning part followed by None reasoning
    msg3 = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentReasoningPart(
                reasoning="First reasoning",
            ),
            IncompleteAssistantAIMessageContentReasoningPart(
                reasoning=None,
            ),
        ],
    )
    assert msg3.all_text == "<thinking>First reasoning</thinking>\n"

    # Test with None reasoning followed by reasoning
    msg4 = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentReasoningPart(
                reasoning=None,
            ),
            IncompleteAssistantAIMessageContentReasoningPart(
                reasoning="Second reasoning",
            ),
        ],
    )
    assert msg4.all_text == "<thinking>Second reasoning</thinking>\n"

    # Test with mixed content types
    msg5 = IncompleteAssistantAIMessage(
        content=[
            IncompleteAssistantAIMessageContentTextPart(text="Some text"),
            IncompleteAssistantAIMessageContentReasoningPart(
                reasoning="First reasoning",
            ),
            IncompleteAssistantAIMessageContentTextPart(text="More text"),
            IncompleteAssistantAIMessageContentReasoningPart(
                reasoning="Second reasoning",
            ),
        ],
    )
    assert msg5.all_text == (
        "Some text"
        "\n<thinking>: First reasoning</thinking>\n"
        "More text"
        "\n<thinking>: Second reasoning</thinking>\n"
    )
