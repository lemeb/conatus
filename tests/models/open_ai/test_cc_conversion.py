"""Tests for the OpenAI chat completion conversion."""
# Fine not to have perfect docstrings here, as this is a test file.
# ruff: noqa: DOC201

import pytest

from conatus.models.inputs_outputs.content_parts import (
    IncompleteAssistantAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    IncompleteAssistantAIMessage,
    SystemAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import IncompleteAIResponse
from conatus.models.open_ai.cc_conversion import (
    OpenAIChatCompletionConverters as OAICCConverters,
)
from tests.fixtures.mock_messages.open_ai import (
    ContentCompliance,
    ContentComplianceAsDC,
    ContentComplianceAsTD,
    content_compliance_base_model_schema_cc,
    content_compliance_dataclass_list_schema_cc,
    content_compliance_dataclass_schema_cc,
    content_compliance_td_model_schema_cc,
    converted_openai_prompt_with_image_cc,
    converted_openai_prompt_with_reasoning_cc,
    converted_openai_prompt_with_refusal_cc,
    converted_openai_prompt_with_system_message_cc,
    converted_openai_prompt_with_tool_response_cc,
    mock_response_no_tool_calls_after_processing,
    mock_response_with_tool_calls_after_processing,
    openai_developer_message_cc,
    openai_json_schema,
    openai_mock_response_no_tool_calls_cc,
    openai_mock_response_with_tool_calls_cc,
    openai_prompt_with_image,
    openai_prompt_with_reasoning,
    openai_prompt_with_refusal,
    openai_prompt_with_simple_message,
    openai_prompt_with_tool_response,
    openai_system_message_cc,
    openai_user_messages_cc,
    original_prompt,
    original_prompt_no_tool_calls,
)

###############################################################################
# FIXTURES
###############################################################################


@pytest.fixture
def system_message() -> SystemAIMessage:
    """A system message."""
    return SystemAIMessage(
        content="You are a helpful assistant.",
    )


###############################################################################
# TESTS CONVERSIONS OF CONATUS MESSAGES TO OPENAI MESSAGES
###############################################################################


def test_system_message_is_properly_converted(
    system_message: SystemAIMessage,
) -> None:
    """Test the system message is properly converted."""
    assert (
        OAICCConverters.system_message_to_openai_system_message(
            system_message, model_name="gpt-4o"
        )
        == openai_system_message_cc
    )


def test_developer_message_is_properly_converted(
    system_message: SystemAIMessage,
) -> None:
    """Test the developer message is properly converted."""
    assert (
        OAICCConverters.system_message_to_openai_system_message(
            system_message, model_name="o1-mini"
        )
        == openai_developer_message_cc
    )


def test_ai_tools_are_properly_converted() -> None:
    """Test the AI tools are properly converted."""
    assert (
        OAICCConverters.ai_prompt_tools_to_openai_tools(original_prompt.tools)
        == openai_json_schema
    )
    assert OAICCConverters.ai_prompt_tools_to_openai_tools(None) is None


def test_openai_prompt_with_refusal_is_properly_converted_cc() -> None:
    """Test the openai prompt with refusal is properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_refusal.messages
        )
        == converted_openai_prompt_with_refusal_cc
    )


def test_ai_prompt_messages_are_properly_converted_cc() -> None:
    """Test the AI prompt messages are properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
            original_prompt.messages
        )
        == openai_user_messages_cc
    )


def test_openai_response_is_properly_converted_cc() -> None:
    """Test the openai mock response with tool calls."""
    assert (
        OAICCConverters.openai_response_to_ai_response(
            raw_response=openai_mock_response_with_tool_calls_cc,
            prompt=original_prompt,
        )
        == mock_response_with_tool_calls_after_processing
    )


def test_openai_response_is_properly_converted_no_tool_calls_cc() -> None:
    """Test the openai mock response with no tool calls."""
    assert (
        OAICCConverters.openai_response_to_ai_response(
            raw_response=openai_mock_response_no_tool_calls_cc,
            prompt=original_prompt_no_tool_calls,
        )
        == mock_response_no_tool_calls_after_processing
    )


###############################################################################
# TESTS CONVERSIONS OF AI PROMPT MESSAGES TO OPENAI MESSAGES
###############################################################################


def test_openai_prompt_with_image_is_properly_converted() -> None:
    """Test the openai prompt with image is properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_image.messages
        )
        == converted_openai_prompt_with_image_cc
    )


def test_openai_prompt_with_tool_response_is_properly_converted() -> None:
    """Test the openai prompt with tool response is properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_tool_response.messages
        )
        == converted_openai_prompt_with_tool_response_cc
    )


def test_openai_prompt_with_reasoning_is_properly_converted() -> None:
    """Test the openai prompt with reasoning is properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_reasoning.messages
        )
        == converted_openai_prompt_with_reasoning_cc
    )


def test_openai_prompt_with_system_msg_is_properly_converted() -> None:
    """Test the openai prompt with system prompt is properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_simple_message.messages
        )
        == converted_openai_prompt_with_system_message_cc
    )


###############################################################################
# TESTS CONVERSIONS OF OPENAI ASSISTANT MESSAGES TO ASSISTANT AI MESSAGES
###############################################################################


def test_add_incomplete_assistant_ai_message_cc() -> None:
    tool_calls_assistant_msg = (
        OAICCConverters.openai_assistant_message_to_assistant_ai_message(
            openai_mock_response_with_tool_calls_cc.choices[0].message
        )
    )
    assert tool_calls_assistant_msg + None == tool_calls_assistant_msg
    assert None + tool_calls_assistant_msg == tool_calls_assistant_msg
    assert tool_calls_assistant_msg.all_text is None

    tool_calls_assistant_msg.content.extend(
        [
            IncompleteAssistantAIMessageContentTextPart(text=None),
        ]
    )
    assert tool_calls_assistant_msg.all_text is None

    tool_calls_assistant_msg.content.extend(
        [
            IncompleteAssistantAIMessageContentTextPart(text="something"),
        ]
    )
    assert tool_calls_assistant_msg.all_text == "something"

    tool_calls_assistant_msg.content.extend(
        [
            IncompleteAssistantAIMessageContentTextPart(text=None),
            IncompleteAssistantAIMessageContentTextPart(text=" beautiful"),
        ]
    )
    assert tool_calls_assistant_msg.all_text == "something beautiful"


def test_add_incomplete_ai_response_cc() -> None:
    tool_calls_assistant_msg = (
        OAICCConverters.openai_assistant_message_to_assistant_ai_message(
            openai_mock_response_with_tool_calls_cc.choices[0].message
        )
    )
    response = IncompleteAIResponse(
        message_received=tool_calls_assistant_msg,
    )
    response2 = IncompleteAIResponse(
        message_received=IncompleteAssistantAIMessage(),
    )

    assert response + None == response
    assert None + response == response
    assert response + response2 == response
    assert response2 + response == response

    assert response.messages_sent == AIPrompt().messages


###############################################################################
# TESTS CONVERSIONS OF OUTPUT SCHEMA TO OPENAI OUTPUT SCHEMA
###############################################################################


@pytest.fixture
def prompt_with_output_schema_base_model() -> AIPrompt[ContentCompliance]:
    """A prompt with a base model output schema."""
    return AIPrompt(
        user="hi",
        output_schema=ContentCompliance,
    )


def test_conversion_of_output_schema_to_openai_output_schema(
    prompt_with_output_schema_base_model: AIPrompt[ContentCompliance],
) -> None:
    """Test the conversion of output schema to openai output schema."""
    attempted_schema, conversion_was_necessary = (
        OAICCConverters.convert_output_schema_to_openai_output_schema(
            prompt_with_output_schema_base_model.output_schema_type_adapter,  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]
            strict_mode=True,
        )
    )

    assert attempted_schema == content_compliance_base_model_schema_cc
    assert conversion_was_necessary is False


@pytest.fixture
def prompt_with_output_schema_td() -> AIPrompt[ContentComplianceAsTD]:
    """A prompt with a TypedDict output schema."""
    return AIPrompt(
        user="hi",
        output_schema=ContentComplianceAsTD,
    )


def test_conversion_of_output_schema_to_openai_output_schema_td(
    prompt_with_output_schema_td: AIPrompt[ContentComplianceAsTD],
) -> None:
    """Test the conversion of output schema to openai output schema."""
    attempted_schema, conversion_was_necessary = (
        OAICCConverters.convert_output_schema_to_openai_output_schema(
            prompt_with_output_schema_td.output_schema_type_adapter,  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
            strict_mode=True,
        )
    )

    assert attempted_schema == content_compliance_td_model_schema_cc
    assert conversion_was_necessary is False


@pytest.fixture
def prompt_with_output_schema_dataclass() -> AIPrompt[ContentComplianceAsDC]:
    """A prompt with a dataclass output schema."""
    return AIPrompt(
        user="hi",
        output_schema=ContentComplianceAsDC,
    )


def test_conversion_of_output_schema_to_openai_output_schema_dataclass(
    prompt_with_output_schema_dataclass: AIPrompt[ContentComplianceAsDC],
) -> None:
    """Test the conversion of output schema to openai output schema."""
    attempted_schema, conversion_was_necessary = (
        OAICCConverters.convert_output_schema_to_openai_output_schema(
            prompt_with_output_schema_dataclass.output_schema_type_adapter,  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
            strict_mode=True,
        )
    )

    assert attempted_schema == content_compliance_dataclass_schema_cc
    assert conversion_was_necessary is False


@pytest.fixture
def prompt_with_output_schema_dataclass_list() -> AIPrompt[
    list[ContentComplianceAsDC]
]:
    """A prompt with a dataclass list output schema."""
    return AIPrompt(
        user="hi",
        output_schema=list[ContentComplianceAsDC],
    )


def test_conversion_of_output_schema_to_openai_output_schema_dataclass_list(
    prompt_with_output_schema_dataclass_list: AIPrompt[
        list[ContentComplianceAsDC]
    ],
) -> None:
    """Test the conversion of output schema to openai output schema."""
    attempted_schema, conversion_was_necessary = (
        OAICCConverters.convert_output_schema_to_openai_output_schema(
            prompt_with_output_schema_dataclass_list.output_schema_type_adapter,  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
            strict_mode=True,
        )
    )

    assert attempted_schema == content_compliance_dataclass_list_schema_cc
    assert conversion_was_necessary is True


def test_conversion_of_none_output_schema() -> None:
    """Test the conversion of none output schema."""
    attempted_schema, conversion_was_necessary = (
        OAICCConverters.convert_output_schema_to_openai_output_schema(
            None, strict_mode=True
        )
    )
    assert attempted_schema is None
    assert conversion_was_necessary is False
