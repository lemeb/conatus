"""Testing the models."""
# pyright: reportPrivateUsage=false

import os
from dataclasses import dataclass
from typing import TypedDict, cast

import pytest
from openai import NOT_GIVEN
from openai._client import AsyncOpenAI

from conatus.actions.action import action
from conatus.models.base import NotGiven
from conatus.models.messages import (
    AIPrompt,
    AIResponse,
    AIToolCall,
    AIToolSpecification,
    AssistantAIMessage,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    CompletionUsage,
    DeveloperAIMessage,
    UserAIMessage,
)
from conatus.models.open_ai import (
    OpenAIModel,
    OpenAIModelConfig,
)
from conatus.utils.errors import OpenAIAPIKeyMissingError
from tests.fixtures.mock_messages.open_ai import (
    converted_openai_prompt_with_image,
    converted_openai_prompt_with_system_prompt,
    converted_openai_prompt_with_tool_response,
    mock_response_no_tool_calls_after_processing,
    mock_response_with_tool_calls,
    mock_response_with_tool_calls_after_processing,
    mock_response_with_tool_calls_tool_responses,
    openai_json_schema,
    openai_mock_response_no_tool_calls,
    openai_mock_response_with_tool_calls,
    openai_prompt_with_image,
    openai_prompt_with_system_and_dev_prompt,
    openai_prompt_with_system_prompt,
    openai_prompt_with_tool_response,
    openai_user_messages,
    original_prompt,
    original_prompt_no_tool_calls,
)


def test_not_given() -> None:
    """Test the NotGiven class."""
    assert bool(NotGiven()) is False
    assert repr(NotGiven()) == "NOT_GIVEN"


@pytest.fixture
def openai_model() -> OpenAIModel:
    """Get an OpenAI model.

    Returns:
        The OpenAI model.
    """
    return OpenAIModel(client=AsyncOpenAI(api_key="fake"), model_name="gpt-4o")


def test_ai_prompt_messages_are_properly_converted(
    openai_model: OpenAIModel,
) -> None:
    """Test the AI prompt messages are properly converted."""
    assert (
        openai_model._ai_prompt_messages_to_openai_messages(
            original_prompt.messages
        )
        == openai_user_messages
    )


def test_ai_tools_are_properly_converted(openai_model: OpenAIModel) -> None:
    """Test the AI tools are properly converted."""
    assert (
        openai_model._ai_prompt_tools_to_openai_tools(original_prompt.tools)
        == openai_json_schema
    )
    assert openai_model._ai_prompt_tools_to_openai_tools(None) is None


def test_openai_response_is_properly_converted(
    openai_model: OpenAIModel,
) -> None:
    """Test the openai mock response with tool calls."""
    assert (
        openai_model._openai_response_to_ai_response(
            raw_response=openai_mock_response_with_tool_calls,
            prompt=original_prompt,
        )
        == mock_response_with_tool_calls_after_processing
    )


def test_openai_response_is_properly_converted_no_tool_calls(
    openai_model: OpenAIModel,
) -> None:
    """Test the openai mock response with no tool calls."""
    assert (
        openai_model._openai_response_to_ai_response(
            raw_response=openai_mock_response_no_tool_calls,
            prompt=original_prompt_no_tool_calls,
        )
        == mock_response_no_tool_calls_after_processing
    )


def test_openai_prompt_with_image_is_properly_converted(
    openai_model: OpenAIModel,
) -> None:
    """Test the openai prompt with image is properly converted."""
    assert (
        openai_model._ai_prompt_messages_to_openai_messages(
            openai_prompt_with_image.messages
        )
        == converted_openai_prompt_with_image
    )


def test_openai_prompt_with_tool_response_is_properly_converted(
    openai_model: OpenAIModel,
) -> None:
    """Test the openai prompt with tool response is properly converted."""
    assert (
        openai_model._ai_prompt_messages_to_openai_messages(
            openai_prompt_with_tool_response.messages
        )
        == converted_openai_prompt_with_tool_response
    )


def test_openai_prompt_with_system_prompt_is_properly_converted(
    openai_model: OpenAIModel,
) -> None:
    """Test the openai prompt with system prompt is properly converted."""
    assert (
        openai_model._ai_prompt_messages_to_openai_messages(
            openai_prompt_with_system_prompt.messages
        )
        == converted_openai_prompt_with_system_prompt
    )


def test_conversion_of_tool_call_arguments_to_dict() -> None:
    """Test the conversion of tool call arguments."""
    content = mock_response_with_tool_calls.message_received.content
    assert (
        cast(
            "AssistantAIMessageContentToolCallPart", content[1]
        ).tool_call.arguments_as_dict
    ) == {
        "html": "<<var:test_var0>>",
        "class_": None,
        "href": None,
        "id": None,
        "tag": None,
        "attrs_pairs": None,
        "treat_as_regex": None,
    }


def test_conversion_of_tool_call_arguments_to_str() -> None:
    """Test the conversion of tool call arguments."""
    tool_call_mock = AssistantAIMessageContentToolCallPart(
        tool_call=AIToolCall(
            id="fake_id",
            name="fn_name",
            returned_arguments=(
                {
                    "html": "<<var:test_var0>>",
                    "class_": None,
                    "href": None,
                    "id": None,
                    "tag": None,
                    "attrs_pairs": None,
                    "treat_as_regex": None,
                }
            ),
            type="function",
        ),
        type="tool_call",
    )
    assert (tool_call_mock.tool_call.arguments_as_str) == (
        '{"html": "<<var:test_var0>>",'
        ' "class_": null, "href": null, "id": null, '
        '"tag": null, "attrs_pairs": null, "treat_as_regex": null}'
    )


def test_conversion_of_tool_call_arguments_to_dict_when_dict() -> None:
    """Test the conversion of tool call arguments."""
    arguments = {
        "html": "<<var:test_var0>>",
        "class_": None,
        "href": None,
        "id": None,
        "tag": None,
        "attrs_pairs": None,
        "treat_as_regex": None,
    }
    tool_call_mock = AssistantAIMessageContentToolCallPart(
        tool_call=AIToolCall(
            id="fake_id",
            name="fn_name",
            returned_arguments=arguments,
            type="function",
        ),
        type="tool_call",
    )
    assert (tool_call_mock.tool_call.arguments_as_dict) == arguments


def test_deficient_tool_call_arguments() -> None:
    """Test the conversion of tool call arguments."""
    # The deficient aspect here is that the tool call arguments is a list
    tool_call_mock = AssistantAIMessageContentToolCallPart(
        tool_call=AIToolCall(
            id="fake_id",
            name="fn_name",
            returned_arguments=("[1, 2, 3]"),
            type="function",
        ),
        type="tool_call",
    )
    with pytest.raises(
        TypeError,
        match=(
            r"The returned arguments are not a dictionary\. "
            r"This is likely a bug in the AI provider\."
        ),
    ):
        _ = tool_call_mock.tool_call.arguments_as_dict


def test_prompt_from_str() -> None:
    """Test the prompt from str."""
    prompt = AIPrompt.from_str("What is the sum of 2222 and 3828?")
    assert prompt.messages == [
        UserAIMessage(content="What is the sum of 2222 and 3828?", role="user")
    ]
    assert prompt.tools is None


def test_prompt_easy_init() -> None:
    @action
    def add_two_numbers(a: int, b: int) -> int:
        """Add two numbers.

        Args:
            a: The first number.
            b: The second number.

        Returns:
            The sum of the two numbers.
        """
        return a + b

    prompt = AIPrompt.easy_init(
        user_prompt="what is the sum of 2222 and 3828?",
        actions=[add_two_numbers],
    )
    assert prompt.messages == [
        UserAIMessage(content="what is the sum of 2222 and 3828?", role="user"),
    ]
    assert prompt.tools == [
        AIToolSpecification(
            name="test_prompt_easy_init-<locals>-add_two_numbers",
            json_schema_pydantic_model=(
                add_two_numbers._pydantic_models.json_schema
            ),
        )
    ]


def test_prompt_easy_init_with_developer_prompt() -> None:
    prompt = AIPrompt.easy_init(
        developer_prompt="Use the tools if necessary",
        user_prompt="what is the sum of 2222 and 3828?",
    )
    assert prompt.messages == [
        DeveloperAIMessage(
            content="Use the tools if necessary",
            role="developer",
        ),
        UserAIMessage(content="what is the sum of 2222 and 3828?", role="user"),
    ]
    assert prompt.tools is None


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
    )
    assert usage0 + usage1 + usage2 == CompletionUsage(
        prompt_tokens=30,
        completion_tokens=60,
        total_tokens=90,
        extra_fields={"extra_field_0": 4, "extra_field_1": 2},
    )

    assert usage0 + None == usage0
    assert usage0 + usage1 == usage1.__radd__(usage0)


def test_openai_prompt_with_system_and_dev_prompt() -> None:
    assert openai_prompt_with_system_and_dev_prompt.maybe_developer_prompt == (
        "you should try to identify things in an image.\nplease? :)"
    )


def test_maybe_developer_prompt_is_none() -> None:
    assert original_prompt_no_tool_calls.maybe_developer_prompt is None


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


def test_openai_model_get_api_key_gets_from_osenv() -> None:
    """Test the OpenAI model get API key."""

    os.environ["ALWAYS_USE_MOCK"] = "false"
    old_value = os.environ.pop("OPENAI_API_KEY", None)
    os.environ["OPENAI_API_KEY"] = "fake"
    model = OpenAIModel(model_name="gpt-4o")
    assert model.client.api_key == "fake"
    os.environ["OPENAI_API_KEY"] = old_value or "fake"
    os.environ["ALWAYS_USE_MOCK"] = "true"


def test_openai_model_get_api_key_fails_no_osenv() -> None:
    """Test the OpenAI model get API key."""

    os.environ["ALWAYS_USE_MOCK"] = "false"
    old_value = os.environ.pop("OPENAI_API_KEY", None)
    with pytest.raises(OpenAIAPIKeyMissingError):
        _ = OpenAIModel(model_name="gpt-4o")
    os.environ["OPENAI_API_KEY"] = old_value or "fake"
    os.environ["ALWAYS_USE_MOCK"] = "true"


def test_openai_model_get_api_key_fails_no_cls_var() -> None:
    """Test the OpenAI model get API key."""
    os.environ["ALWAYS_USE_MOCK"] = "false"
    api_key_env_var = OpenAIModel.api_key_env_variable
    OpenAIModel.api_key_env_variable = None  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]
    with pytest.raises(
        ValueError,
        match="You need to set the `api_key_env_variable` class attribute ",
    ):
        _ = OpenAIModel(model_name="gpt-4o")
    OpenAIModel.api_key_env_variable = api_key_env_var
    os.environ["ALWAYS_USE_MOCK"] = "true"


def test_openai_model_with_config() -> None:
    """Test the OpenAI model with config."""
    first_model = OpenAIModel(model_name="gpt-4o", api_key="blah")
    assert first_model.config.model_name == "gpt-4o"
    second_model = first_model.with_config(
        config=OpenAIModelConfig(model_name="gpt-4o-mini")
    )
    assert second_model.config.model_name == "gpt-4o-mini"


def test_openai_model_reconcile_config() -> None:
    """Test the OpenAI model with config."""
    assert (
        OpenAIModel(
            config=OpenAIModelConfig(model_name="gpt-4o-mini")
        ).config.model_name
        == "gpt-4o-mini"
    )


def test_openai_model_call_with_mock() -> None:
    """Test the OpenAI model call with mock."""
    assert OpenAIModel(config=OpenAIModelConfig(use_mock=True)).call(
        prompt=original_prompt_no_tool_calls
    ) == AIResponse(
        messages_sent=original_prompt_no_tool_calls.messages,
        message_received=AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(text="hi, how are you?"),
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        id="mock_tool_call_id",
                        name="mock_function_name",
                        returned_arguments="mock_arguments",
                        type="function",
                    )
                ),
            ],
            role="assistant",
            refusal=None,
        ),
        finish_reason="stop",
        usage=CompletionUsage(
            prompt_tokens=101, completion_tokens=102, total_tokens=203
        ),
    )


def test_to_kwargs() -> None:
    """Test the to_kwargs method."""
    assert OpenAIModelConfig().to_kwargs() == {
        "max_tokens": 4096,
        "model_name": "gpt-4o",
        "stdout_mode": "normal",
        "stream": False,
        "temperature": NOT_GIVEN,
        "use_mock": False,
        "timeout": NOT_GIVEN,
    }


def test_to_kwargs_with_spec_and_not_given() -> None:
    """Test the to_kwargs method."""

    class MySpecTD(TypedDict):
        temperature: float
        max_tokens: int
        timeout: float | None | NotGiven

    assert OpenAIModelConfig().to_kwargs(
        specification=MySpecTD,
        not_given_sentinel=NOT_GIVEN,
    ) == {
        "max_tokens": 4096,
    }


def test_to_kwargs_fails_no_typed_dict() -> None:
    """Test the to_kwargs method."""

    @dataclass
    class MySpec:
        temperature: float
        max_tokens: int
        timeout: float | None | NotGiven

    with pytest.raises(
        TypeError,
        match="The specification must be a TypedDict",
    ):
        _ = OpenAIModelConfig().to_kwargs(
            specification=MySpec,
            not_given_sentinel=NOT_GIVEN,
        )


def test_openai_model_simple_call_with_mock() -> None:
    """Test the OpenAI model simple call with mock."""
    assert (
        OpenAIModel(config={"use_mock": True}).simple_call("blah")
        == OpenAIModel._default_mock_msg
    )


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
