"""Testing the conversion of Conatus messages to Google GenAI messages."""

# Fine not to have perfect docstrings here, as this is a test file.
# ruff: noqa: DOC201
import sys
from typing import TYPE_CHECKING

import pytest
from google.genai import types
from pydantic import BaseModel, TypeAdapter

from conatus.models.google.conversion import GoogleConverters
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentReasoningPart,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    IncompleteAssistantAIMessageContentTextPart,
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AssistantAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import IncompleteAIResponse
from conatus.models.inputs_outputs.tool_calls import AIToolCall
from tests.fixtures.google import (
    dim_lights_impl,
    google_conv1_ai_response,
    google_conv1_prompt,
    google_conv1_stream_response,
    google_conv2_ai_prompt,
    google_conv2_expected_output,
    google_conv2_raw_response_stream,
    google_conv_0_ai_response,
    google_conv_0_call_args,
    google_conv_0_raw_response_as_bm,
    google_conv_0_system,
    google_conv_0_user,
    power_disco_ball_impl,
    start_music_impl,
)

if TYPE_CHECKING:
    from conatus_common._types import ParamType

################################################################################
# FIXTURES
################################################################################


@pytest.fixture
def conv0_prompt() -> AIPrompt:
    """The prompt for the first conversation."""
    return AIPrompt(
        google_conv_0_user,
        system=google_conv_0_system,
        actions=[power_disco_ball_impl, start_music_impl, dim_lights_impl],
    )


################################################################################
# AI PROMPT TO GOOGLE MESSAGES
################################################################################


def test_ai_prompt_to_google_messages(conv0_prompt: AIPrompt) -> None:
    """Test the conversion of a Conatus prompt to Google GenAI messages."""
    messages = GoogleConverters.ai_prompt_to_google_messages(
        conv0_prompt.messages
    )
    messages_as_dicts = [m.model_dump() for m in messages]
    assert messages_as_dicts == google_conv_0_call_args["messages"]


def test_ai_prompt_tools_to_google_tools(conv0_prompt: AIPrompt) -> None:
    """Test the conversion of a Conatus prompt to Google GenAI tools."""
    tools = GoogleConverters.ai_prompt_tools_to_google_tools(conv0_prompt)
    assert tools == google_conv_0_call_args["tools"]


def test_assistant_ai_message_to_google_msg() -> None:
    """Test conversion of assistant message to Google format."""
    # Test with text part
    message0 = AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(text="Hello, world!"),
        ]
    )
    result0 = GoogleConverters.assistant_ai_message_to_google_msg(message0)
    assert result0.role == "model"
    assert result0.parts is not None
    assert len(result0.parts) == 1
    assert result0.parts[0].text == "Hello, world!"

    # Test with tool call part
    message1 = AssistantAIMessage(
        content=[
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="test_id",
                    name="test_tool",
                    returned_arguments='{"arg": "value"}',
                    type="function",
                )
            )
        ]
    )
    result1 = GoogleConverters.assistant_ai_message_to_google_msg(message1)
    assert result1.role == "model"
    assert result1.parts is not None
    assert len(result1.parts) == 1
    assert result1.parts[0].function_call is not None
    assert result1.parts[0].function_call.id == "test_id"
    assert result1.parts[0].function_call.name == "test_tool"
    assert result1.parts[0].function_call.args == {"arg": "value"}

    # Test with reasoning part
    message2 = AssistantAIMessage(
        content=[
            AssistantAIMessageContentReasoningPart(reasoning="Let me think...")
        ]
    )
    result2 = GoogleConverters.assistant_ai_message_to_google_msg(message2)
    assert result2.role == "model"
    assert result2.parts is not None
    assert len(result2.parts) == 1
    assert result2.parts[0].text == "Let me think..."
    assert result2.parts[0].thought is True

    messages = [message0, message1, message2]
    results = GoogleConverters.ai_prompt_to_google_messages(messages)
    assert len(results) == len(messages)
    assert results[0] == result0
    assert results[1] == result1
    assert results[2] == result2


def test_user_ai_message_to_google_msg() -> None:
    """Test conversion of user message to Google format."""
    # Test with text part
    message = UserAIMessage(
        content=[UserAIMessageContentTextPart(text="Hello, world!")]
    )
    result = GoogleConverters.user_ai_message_to_google_msg(message)
    assert result.role == "user"
    assert result.parts is not None
    assert len(result.parts) == 1
    assert result.parts[0].text == "Hello, world!"

    # Test with image part
    message = UserAIMessage(
        content=[
            UserAIMessageContentImagePart(
                image_data="iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y6LZf8AAAAASUVORK5CYII=",
                is_base64=True,
            )
        ]
    )
    result = GoogleConverters.user_ai_message_to_google_msg(message)
    assert result.role == "user"
    assert result.parts is not None
    assert len(result.parts) == 1
    assert result.parts[0].inline_data is not None
    assert result.parts[0].inline_data.mime_type == "image/jpeg"

    # Test with mixed content
    parts: list[
        UserAIMessageContentTextPart | UserAIMessageContentImagePart
    ] = [
        UserAIMessageContentTextPart(text="Look at this image:"),
        UserAIMessageContentImagePart(
            image_data="iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y6LZf8AAAAASUVORK5CYII=",
            is_base64=True,
        ),
    ]
    message = UserAIMessage(content=parts)
    result = GoogleConverters.user_ai_message_to_google_msg(message)
    assert result.role == "user"
    assert result.parts is not None
    assert len(result.parts) == len(parts)
    assert result.parts[0].text == "Look at this image:"
    assert result.parts[1].inline_data is not None


def test_ai_prompt_to_google_messages_with_tool_response() -> None:
    """Test conversion of tool response message to Google format."""
    tool_response = ToolResponseAIMessage(
        tool_call_id="test_id",
        tool_name="test_tool",
        content={"response": "response content"},
        success=True,
    )
    messages = GoogleConverters.ai_prompt_to_google_messages([tool_response])
    assert len(messages) == 1
    assert messages[0].role == "user"
    assert messages[0].parts is not None
    assert len(messages[0].parts) == 1
    assert messages[0].parts[0].function_response is not None
    assert messages[0].parts[0].function_response.id == "test_id"
    assert messages[0].parts[0].function_response.name == "test_tool"
    assert messages[0].parts[0].function_response == types.FunctionResponse(
        id="test_id",
        name="test_tool",
        response={"response": "response content"},
    )


def test_assistant_ai_message_with_refusal() -> None:
    """Test conversion of assistant message with refusal part."""
    message = AssistantAIMessage(
        content=[
            AssistantAIMessageContentRefusalPart(refusal="I cannot do that")
        ]
    )
    result = GoogleConverters.assistant_ai_message_to_google_msg(message)
    assert result.role == "model"
    assert result.parts is not None
    assert len(result.parts) == 0  # Refusal parts should be ignored


################################################################################
# CONVERT OUTPUT SCHEMA TO GOOGLE TOOL
################################################################################


def test_convert_output_schema_to_google_tool() -> None:
    """Test conversion of output schema to Google tool format."""

    class TestSchema(BaseModel):
        name: str
        age: int

    schema_adapter: TypeAdapter[ParamType] = TypeAdapter(TestSchema)
    schema, conversion_was_necessary = (
        GoogleConverters.convert_output_schema_to_google_tool(schema_adapter)
    )
    assert conversion_was_necessary is False
    assert schema is not None
    assert schema.get("type") == "object"
    assert "properties" in schema
    properties = schema["properties"]
    assert properties is not None
    assert "name" in properties
    assert "age" in properties
    name_prop = properties["name"]
    age_prop = properties["age"]
    assert name_prop is not None
    assert age_prop is not None
    assert name_prop.get("type") == "string"
    assert age_prop.get("type") == "integer"


def test_convert_output_schema_to_google_tool_none() -> None:
    """Test conversion of output schema when schema is None."""
    schema, conversion_was_necessary = (
        GoogleConverters.convert_output_schema_to_google_tool(None)
    )
    assert schema is None
    assert conversion_was_necessary is False


def test_convert_output_schema_to_google_tool_strict_mode() -> None:
    """Test conversion of output schema with strict mode enabled."""

    class TestSchema(BaseModel):
        name: str
        age: int

    schema_adapter: TypeAdapter[ParamType] = TypeAdapter(TestSchema)
    schema, conversion_was_necessary = (
        GoogleConverters.convert_output_schema_to_google_tool(
            schema_adapter, strict_mode=True
        )
    )

    assert conversion_was_necessary is False
    assert schema is not None
    assert schema.get("type") == "object"
    assert "properties" in schema
    assert "required" in schema
    assert schema["required"] is not None
    assert "name" in schema["required"]
    assert "age" in schema["required"]


def test_ai_prompt_tools_to_google_tools_none() -> None:
    """Test conversion of prompt tools when tools is None."""
    prompt = AIPrompt("test message")
    result = GoogleConverters.ai_prompt_tools_to_google_tools(prompt)
    assert result is None


################################################################################
# GOOGLE RESPONSE TO AI RESPONSE
################################################################################


def test_google_converters_response_to_ai_response(
    conv0_prompt: AIPrompt,
) -> None:
    """Test the conversion of a Google GenAI response to a Conatus response."""
    response = GoogleConverters.google_response_to_ai_response(
        google_conv_0_raw_response_as_bm, conv0_prompt
    ).complete()
    assert response == google_conv_0_ai_response


def test_google_converters_response_to_ai_response_stream() -> None:
    """Test the conversion of a Google GenAI response to a Conatus response."""
    response = IncompleteAIResponse(prompt=google_conv1_prompt)
    for chunk in google_conv1_stream_response:
        response += GoogleConverters.google_response_to_ai_response(
            types.GenerateContentResponse(**chunk),  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]
            google_conv1_prompt,
        )
    # NOTE: We only test after 3.12 since there are slight differences in the
    # way that enums are printed.
    if sys.version_info >= (3, 12):  # pragma: no branch
        assert response.complete() == google_conv1_ai_response


def test_converters_response_to_ai_response_stream_output_schema() -> None:
    """Test the conversion of a Google GenAI response to a Conatus response."""
    response = IncompleteAIResponse(prompt=google_conv2_ai_prompt)
    for chunk in google_conv2_raw_response_stream:
        response += GoogleConverters.google_response_to_ai_response(
            types.GenerateContentResponse(**chunk),  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
            google_conv2_ai_prompt,
        )
    r = response.complete(output_schema_was_converted_to_item_object=True)
    assert r.structured_output == google_conv2_expected_output


def test_google_response_usage_to_completion_usage() -> None:
    """Test conversion of Google response usage to completion usage."""
    prompt_tokens = 100
    completion_tokens = 200
    cached_content_token_count = 50
    tool_use_prompt_token_count = 25
    total_token_count = prompt_tokens + completion_tokens
    usage_metadata = types.GenerateContentResponseUsageMetadata(
        prompt_token_count=prompt_tokens,
        candidates_token_count=completion_tokens,
        total_token_count=total_token_count,
        cached_content_token_count=cached_content_token_count,
        tool_use_prompt_token_count=tool_use_prompt_token_count,
    )

    result = GoogleConverters.google_response_usage_to_completion_usage(
        usage_metadata, model_name="test-model"
    )

    assert result is not None
    assert result.model_name == "test-model"
    assert result.prompt_tokens == prompt_tokens
    assert result.completion_tokens == completion_tokens
    assert result.total_tokens == total_token_count
    assert result.cached_used_tokens == cached_content_token_count
    assert result.extra_fields == {
        "tools_token_count": tool_use_prompt_token_count
    }

    # Test with None usage metadata
    result = GoogleConverters.google_response_usage_to_completion_usage(
        None, model_name="test-model"
    )
    assert result is None


def test_goog_response_to_assistant_msg() -> None:
    """Test conversion of Google response to assistant message."""
    parts = [
        types.Part(text="Hello"),
        types.Part(
            function_call=types.FunctionCall(
                id="test_id", name="test_tool", args={"arg": "value"}
            )
        ),
        types.Part(text="World", thought=True),
    ]

    result = GoogleConverters.goog_response_to_assistant_msg(parts).complete()
    assert len(result.content) == 1 + 1 + 1
    assert isinstance(result.content[0], AssistantAIMessageContentTextPart)
    assert result.content[0].text == "Hello"
    assert isinstance(result.content[1], AssistantAIMessageContentToolCallPart)
    assert result.content[1].tool_call.call_id == "test_id"
    assert result.content[1].tool_call.name == "test_tool"
    assert isinstance(result.content[2], AssistantAIMessageContentReasoningPart)
    assert result.content[2].reasoning == "World"


def test_google_response_to_ai_response_error_cases() -> None:
    """Test error cases in Google response conversion."""
    # Test with no candidates
    response = types.GenerateContentResponse(candidates=None)
    with pytest.raises(ValueError, match="No candidates found in the response"):
        _ = GoogleConverters.google_response_to_ai_response(
            response, AIPrompt("test")
        )

    # Test with multiple candidates
    response = types.GenerateContentResponse(
        candidates=[
            types.Candidate(content=types.Content(parts=[])),
            types.Candidate(content=types.Content(parts=[])),
        ]
    )
    with pytest.raises(
        ValueError, match="Expected exactly one candidate in the response"
    ):
        _ = GoogleConverters.google_response_to_ai_response(
            response, AIPrompt("test")
        )

    # Test with no content in candidate
    response = types.GenerateContentResponse(
        candidates=[types.Candidate(content=None)]
    )
    with pytest.raises(ValueError, match="No content found in the candidate"):
        _ = GoogleConverters.google_response_to_ai_response(
            response, AIPrompt("test")
        )

    # Test with no parts in content
    response = types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(parts=None))]
    )
    with pytest.raises(ValueError, match="No parts found in the content"):
        _ = GoogleConverters.google_response_to_ai_response(
            response, AIPrompt("test")
        )


def test_goog_response_to_assistant_msg_function_call_validation() -> None:
    """Test validation of function call name in Google response."""
    parts = [
        types.Part(
            function_call=types.FunctionCall(
                id="test_id",
                name=None,  # Missing name should raise error
                args={"arg": "value"},
            )
        )
    ]
    with pytest.raises(ValueError, match="Function call name is required"):
        _ = GoogleConverters.goog_response_to_assistant_msg(parts)


def test_google_response_to_ai_response_with_prompt_feedback() -> None:
    """Test conversion of Google response with prompt feedback to AIResponse."""
    # Create a response with prompt feedback
    prompt_feedback = types.GenerateContentResponsePromptFeedback(
        block_reason=types.BlockedReason.SAFETY,
        safety_ratings=[
            types.SafetyRating(
                category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
                probability=types.HarmProbability.HIGH,
            )
        ],
    )

    response = types.GenerateContentResponse(
        candidates=[
            types.Candidate(
                content=types.Content(
                    parts=[types.Part(text="Hello")],
                )
            )
        ],
        prompt_feedback=prompt_feedback,
    )

    prompt = AIPrompt("test message")
    result = GoogleConverters.google_response_to_ai_response(response, prompt)

    # Verify the refusal was added
    assert result.message_received.refusal is not None
    assert "As JSON:" in result.message_received.refusal
    assert "block_reason" in result.message_received.refusal
    assert "safety_ratings" in result.message_received.refusal

    # Verify the content is preserved
    assert len(result.message_received.content) == 1
    assert isinstance(
        result.message_received.content[0],
        IncompleteAssistantAIMessageContentTextPart,
    )
    assert result.message_received.content[0].text == "Hello"


def test_google_response_to_ai_response_without_prompt_feedback() -> None:
    """Test conversion of Google response wo/ prompt feedback to AI response."""
    # Create a response wo/ prompt feedback
    response = types.GenerateContentResponse(
        candidates=[
            types.Candidate(
                content=types.Content(
                    parts=[types.Part(text="Hello")],
                )
            )
        ],
        prompt_feedback=None,
    )

    prompt = AIPrompt("test message")
    result = GoogleConverters.google_response_to_ai_response(response, prompt)

    # Verify no refusal was added
    assert result.message_received.refusal is None

    # Verify the content is preserved
    assert len(result.message_received.content) == 1
    assert isinstance(
        result.message_received.content[0],
        IncompleteAssistantAIMessageContentTextPart,
    )
    assert result.message_received.content[0].text == "Hello"
