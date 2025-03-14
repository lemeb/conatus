"""Tests for the OpenAI Responses API."""

from openai.types.responses.response import IncompleteDetails

from conatus.models.inputs_outputs.messages import (
    SystemAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.open_ai.response_conversion import (
    OpenAIResponseConverters as OAIRConverters,
)
from tests.fixtures.mock_messages.open_ai import (
    converted_ai_message_response,
    converted_openai_prompt_with_image_response,
    converted_openai_prompt_with_refusal_response,
    converted_openai_prompt_with_tool_response_response,
    mock_response_with_reasoning,
    mock_response_with_tool_calls_after_processing_response,
    mock_response_with_tool_calls_response,
    openai_prompt_with_image,
    openai_prompt_with_refusal,
    openai_prompt_with_tool_response_response,
    openai_user_messages_response,
    original_prompt,
)


def test_ai_prompt_messages_are_properly_converted_response() -> None:
    assert (
        OAIRConverters.ai_prompt_messages_to_openai_messages(
            original_prompt.messages
        )
        == openai_user_messages_response
    )


def test_openai_prompt_with_refusal_is_properly_converted_response() -> None:
    """Test the openai prompt with refusal is properly converted."""
    assert (
        OAIRConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_refusal.messages
        )
        == converted_openai_prompt_with_refusal_response
    )


def test_openai_response_is_properly_converted_response() -> None:
    """Test the openai mock response with tool calls."""
    assert (
        OAIRConverters.openai_response_to_ai_response(
            raw_response=mock_response_with_tool_calls_response,
            prompt=original_prompt,
            return_incomplete=False,
        )
        == mock_response_with_tool_calls_after_processing_response
    )


def test_openai_input_developer_message_response() -> None:
    """Test the openai input developer message response."""
    dev_msg = "you do your best"
    user_msg = "what's the weather in Tunis today"
    prompt: AIPrompt = AIPrompt(
        user_prompt=user_msg,
        developer_prompt=dev_msg,
    )
    assert OAIRConverters.ai_prompt_messages_to_openai_messages(
        prompt.messages
    ) == [
        {
            "role": "developer",
            "content": [{"type": "input_text", "text": dev_msg}],
            "type": "message",
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "input_text",
                    "text": user_msg,
                }
            ],
            "type": "message",
        },
    ]


def test_openai_input_system_message_response() -> None:
    """Test the openai input system message response."""
    dev_msg = "you do your best"
    user_msg = "what's the weather in Tunis today"
    assert OAIRConverters.ai_prompt_messages_to_openai_messages(
        [
            SystemAIMessage(content=dev_msg),
            UserAIMessage(content=user_msg),
        ]
    ) == [
        {
            "role": "system",
            "content": [{"type": "input_text", "text": dev_msg}],
            "type": "message",
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "input_text",
                    "text": user_msg,
                }
            ],
            "type": "message",
        },
    ]


def test_openai_prompt_with_tool_response_is_properly_converted_response() -> (
    None
):
    """Test the openai prompt with tool response is properly converted."""
    assert (
        OAIRConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_tool_response_response.messages
        )
        == converted_openai_prompt_with_tool_response_response
    )


def test_openai_prompt_with_image_is_properly_converted_response() -> None:
    """Test the openai prompt with image is properly converted."""
    assert (
        OAIRConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_image.messages
        )
        == converted_openai_prompt_with_image_response
    )


def test_openai_response_with_reasoning_is_properly_converted_response() -> (
    None
):
    """Test the openai response with reasoning is properly converted."""
    assert (
        OAIRConverters.openai_assistant_message_to_assistant_ai_message(
            oai_response=mock_response_with_reasoning.output
        ).complete()
        == converted_ai_message_response
    )
    assert (
        OAIRConverters.openai_finish_reason_to_finish_reason(
            raw_response=mock_response_with_reasoning,
            message_received=converted_ai_message_response,
        )
        == "stop"
    )
    mock_response_with_reasoning.incomplete_details = IncompleteDetails(
        reason="max_output_tokens",
    )
    assert (
        OAIRConverters.openai_finish_reason_to_finish_reason(
            raw_response=mock_response_with_reasoning,
            message_received=converted_ai_message_response,
        )
        == "length"
    )
    mock_response_with_reasoning.incomplete_details = IncompleteDetails(
        reason="content_filter",
    )
    assert (
        OAIRConverters.openai_finish_reason_to_finish_reason(
            raw_response=mock_response_with_reasoning,
            message_received=converted_ai_message_response,
        )
        == "content_filter"
    )
