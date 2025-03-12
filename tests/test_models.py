"""Testing the models."""

# pyright: reportPrivateUsage=false

import os
import sys
from dataclasses import dataclass
from typing import TYPE_CHECKING, cast

import pytest
from openai import NOT_GIVEN, AsyncOpenAI

from conatus._types import NotGiven
from conatus.actions.decorators import action
from conatus.models.messages import (
    AIPrompt,
    AIResponse,
    AIToolCall,
    AIToolSpecification,
    AssistantAIMessage,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    CompletionUsage,
    DeveloperAIMessage,
    IncompleteAIResponse,
    IncompleteAIToolCall,
    IncompleteAssistantAIMessage,
    IncompleteAssistantAIMessageContentRefusalPart,
    IncompleteAssistantAIMessageContentTextPart,
    IncompleteAssistantAIMessageContentToolCallPart,
    UserAIMessage,
)
from conatus.models.messages import (
    _merge_str_none_args as merge_str_none,
)
from conatus.models.names import get_model_from_name, get_model_from_provider
from conatus.models.open_ai.cc_conversion import (
    OpenAIChatCompletionConverters as OAICCConverters,
)
from conatus.models.open_ai.open_ai import (
    DEFAULT_OPENAI_MAX_TOKENS,
    OpenAIModel,
    OpenAIModelCallFuncSpec,
    OpenAIModelConfig,
)
from conatus.models.open_ai.response_conversion import (
    OpenAIResponseConverters as OAIRConverters,
)
from conatus.models.prices import prices_dict
from conatus.utils.errors import AIModelAPIKeyMissingError
from tests.fixtures.mock_messages.common import (
    ai_prompt_xxl,
    ai_prompt_xxl_all_text,
    ai_prompt_xxl_to_markdown,
    ai_response_xxl,
    ai_response_xxl_all_text,
    ai_response_xxl_to_markdown,
)
from tests.fixtures.mock_messages.open_ai import (
    converted_openai_prompt_with_image,
    converted_openai_prompt_with_reasoning,
    converted_openai_prompt_with_refusal_cc,
    converted_openai_prompt_with_system_prompt,
    converted_openai_prompt_with_tool_response,
    mock_response_no_tool_calls_after_processing,
    mock_response_with_code_snippet,
    mock_response_with_tool_calls,
    mock_response_with_tool_calls_after_processing,
    mock_response_with_tool_calls_tool_responses,
    openai_json_schema,
    openai_mock_response_no_tool_calls_cc,
    openai_mock_response_with_tool_calls_cc,
    openai_prompt_with_image,
    openai_prompt_with_reasoning,
    openai_prompt_with_refusal,
    openai_prompt_with_system_and_dev_prompt,
    openai_prompt_with_system_prompt,
    openai_prompt_with_tool_response,
    openai_user_messages_cc,
    openai_user_messages_response,
    original_prompt,
    original_prompt_no_tool_calls,
)

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )

if TYPE_CHECKING:
    from conatus._types import ParamType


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


def test_ai_prompt_messages_are_properly_converted() -> None:
    """Test the AI prompt messages are properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
            original_prompt.messages
        )
        == openai_user_messages_cc
    )


def test_ai_prompt_messages_are_properly_converted_response() -> None:
    assert (
        OAIRConverters.ai_prompt_messages_to_openai_messages(
            original_prompt.messages
        )
        == openai_user_messages_response
    )


def test_ai_tools_are_properly_converted() -> None:
    """Test the AI tools are properly converted."""
    assert (
        OAICCConverters.ai_prompt_tools_to_openai_tools(original_prompt.tools)
        == openai_json_schema
    )
    assert OAICCConverters.ai_prompt_tools_to_openai_tools(None) is None


def test_openai_response_is_properly_converted() -> None:
    """Test the openai mock response with tool calls."""
    assert (
        OAICCConverters.openai_response_to_ai_response(
            raw_response=openai_mock_response_with_tool_calls_cc,
            prompt=original_prompt,
        )
        == mock_response_with_tool_calls_after_processing
    )


def test_openai_response_is_properly_converted_no_tool_calls() -> None:
    """Test the openai mock response with no tool calls."""
    assert (
        OAICCConverters.openai_response_to_ai_response(
            raw_response=openai_mock_response_no_tool_calls_cc,
            prompt=original_prompt_no_tool_calls,
        )
        == mock_response_no_tool_calls_after_processing
    )


def test_openai_prompt_with_image_is_properly_converted() -> None:
    """Test the openai prompt with image is properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_image.messages
        )
        == converted_openai_prompt_with_image
    )


def test_openai_prompt_with_tool_response_is_properly_converted() -> None:
    """Test the openai prompt with tool response is properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_tool_response.messages
        )
        == converted_openai_prompt_with_tool_response
    )


def test_openai_prompt_with_reasoning_is_properly_converted() -> None:
    """Test the openai prompt with reasoning is properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_reasoning.messages
        )
        == converted_openai_prompt_with_reasoning
    )


def test_openai_prompt_with_refusal_is_properly_converted() -> None:
    """Test the openai prompt with refusal is properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_refusal.messages
        )
        == converted_openai_prompt_with_refusal_cc
    )


def test_openai_prompt_with_system_prompt_is_properly_converted() -> None:
    """Test the openai prompt with system prompt is properly converted."""
    assert (
        OAICCConverters.ai_prompt_messages_to_openai_messages(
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
            call_id="fake_id",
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
    arguments: dict[str, ParamType] = {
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
            call_id="fake_id",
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
            call_id="fake_id",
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


def test_prompt_easy_init() -> None:
    @action
    def add_two_numbers(a: int, b: int) -> int:  # pragma: no cover
        """Add two numbers.

        Args:
            a: The first number.
            b: The second number.

        Returns:
            The sum of the two numbers.
        """
        return a + b

    prompt = AIPrompt(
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
    prompt = AIPrompt(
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


def test_openai_model_get_api_key_gets_from_os_env() -> None:
    """Test the OpenAI model get API key."""

    os.environ["ALWAYS_USE_MOCK"] = "false"
    old_value = os.environ.pop("OPENAI_API_KEY", None)
    os.environ["OPENAI_API_KEY"] = "fake"
    model = OpenAIModel(model_name="gpt-4o")
    assert model.client.api_key == "fake"
    os.environ["OPENAI_API_KEY"] = old_value or "fake"
    os.environ["ALWAYS_USE_MOCK"] = "true"


def test_openai_model_get_api_key_fails_no_os_env() -> None:
    """Test the OpenAI model get API key."""

    os.environ["ALWAYS_USE_MOCK"] = "false"
    old_value = os.environ.pop("OPENAI_API_KEY", None)
    with pytest.raises(AIModelAPIKeyMissingError):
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


def test_openai_swaps_tokens_when_o_model() -> None:
    """Test the OpenAI model swaps tokens when o_model is given."""
    model = OpenAIModel(
        model_name="o1-mini",
        config={"max_tokens": 100},
    )
    assert model.config.model_name == "o1-mini"
    assert model.config.to_kwargs() == {
        "max_completion_tokens": 100,
        "max_tokens": NOT_GIVEN,
    }


def test_openai_model_reconcile_config() -> None:
    """Test the OpenAI model with config."""
    assert (
        OpenAIModel(
            config=OpenAIModelConfig(model_name="gpt-4o-mini")
        ).config.model_name
        == "gpt-4o-mini"
    )


def test_openai_model_to_kwargs_no_args() -> None:
    """Test the OpenAI model to_kwargs method with no arguments.

    This should give us the specification.
    """
    assert OpenAIModel().config.to_kwargs() == {
        "max_tokens": DEFAULT_OPENAI_MAX_TOKENS,
    }


def test_openai_model_to_kwargs_with_spec() -> None:
    """Test the OpenAI model to_kwargs method with a specification.

    Should do the same thing.
    """
    assert OpenAIModel().config.to_kwargs(
        specification=OpenAIModelCallFuncSpec,
    ) == {
        "max_tokens": DEFAULT_OPENAI_MAX_TOKENS,
    }


def test_openai_model_to_kwargs_with_spec_and_not_given() -> None:
    """Test to_kwargs method with a specification and a sentinel."""
    assert OpenAIModel().config.to_kwargs(
        specification=OpenAIModelCallFuncSpec,
        not_given_sentinel=NOT_GIVEN,
    ) == {"max_tokens": DEFAULT_OPENAI_MAX_TOKENS}


def test_openai_model_call_with_mock() -> None:
    """Test the OpenAI model call with mock."""
    assert OpenAIModel(
        config=OpenAIModelConfig(use_mock=True),
        uses_chat_completion_api=True,
    ).call(prompt=original_prompt_no_tool_calls) == AIResponse(
        messages_sent=original_prompt_no_tool_calls.messages,
        message_received=AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(text="hi, how are you?"),
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        call_id="mock_tool_call_id",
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
            model_name="gpt-4o",
            prompt_tokens=101,
            completion_tokens=102,
            total_tokens=203,
        ),
        uid="mock_id",
    )


def test_to_kwargs() -> None:
    """Test the to_kwargs method."""
    assert OpenAIModelConfig().to_kwargs() == {
        "max_tokens": 4096,
    }


def test_to_kwargs_with_spec_and_not_given() -> None:
    """Test the to_kwargs method."""

    class MySpecTD(TypedDict):
        temperature: float
        max_tokens: int
        timeout: float | NotGiven | None

    assert OpenAIModelConfig().to_kwargs(
        specification=MySpecTD,  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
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
        timeout: float | NotGiven | None

    with pytest.raises(
        TypeError,
        match="The specification must be a TypedDict",
    ):
        _ = OpenAIModelConfig().to_kwargs(
            specification=MySpec,  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
            not_given_sentinel=NOT_GIVEN,
        )


def test_openai_model_simple_call_with_mock() -> None:
    """Test the OpenAI model simple call with mock."""
    assert (
        OpenAIModel(
            config={"use_mock": True}, uses_chat_completion_api=True
        ).simple_call("blah")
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


def test_incomplete_assistant_ai_message_content_text_part_add() -> None:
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


def test_incomplete_assistant_ai_message_content_tool_call_part_add() -> None:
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


def test_incomplete_assistant_ai_message_content_refusal_part_add() -> None:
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


def test_openai_model_simple_call_with_mock_stream(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Test the OpenAI model simple call with mock."""
    model = OpenAIModel(
        config={"use_mock": True, "stdout_mode": "preview"},
        uses_chat_completion_api=True,
    )
    prompt = AIPrompt(user_prompt="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    assert "\x1b[90mWaiting for response from gpt-4o...\x1b[0m" in records.out
    assert "\x1b[0A\x1b[0A\x1b[0A" in records.out


def test_openai_model_simple_call_with_mock_stream_and_no_model_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    model = OpenAIModel(
        config={"use_mock": True, "stdout_mode": "preview"},
        uses_chat_completion_api=True,
    )
    model.config.model_name = None  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]
    prompt = AIPrompt(user_prompt="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    assert "\x1b[90mWaiting for response from model...\x1b[0m" in records.out
    assert "\x1b[0A\x1b[0A\x1b[0A" in records.out


def test_openai_model_simple_call_with_mock_stream_silent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Test the OpenAI model simple call with mock."""
    model = OpenAIModel(
        config={"use_mock": True, "stdout_mode": "silent"},
        uses_chat_completion_api=True,
    )
    prompt = AIPrompt(user_prompt="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    assert not records.out


def test_openai_model_simple_call_with_mock_stream_normal(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Test the OpenAI model simple call with mock."""
    model = OpenAIModel(
        config={"use_mock": True, "stdout_mode": "normal"},
        uses_chat_completion_api=True,
    )
    prompt = AIPrompt(user_prompt="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    assert (
        "The AI is responding, hang tight... (We have received 1 chunks so far)"
        in records.out
    )


def test_merge_str_none() -> None:
    """Test the merge_str_none method."""
    assert merge_str_none("hello", None) == "hello"
    assert merge_str_none(None, "world") == "world"
    assert merge_str_none(None, None) is None
    assert merge_str_none("hello", "world") == "helloworld"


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


def test_all_text_property() -> None:
    assert (
        mock_response_no_tool_calls_after_processing.message_received.all_text
        == "The sum of 2222 and 3828 is 6050."
    )


def test_add_incomplete_assistant_ai_message() -> None:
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


def test_add_incomplete_ai_response() -> None:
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


def test_tool_calls_property() -> None:
    assert mock_response_with_tool_calls.tool_calls == [
        (
            "html_find_all",
            {
                "attrs_pairs": None,
                "class_": None,
                "href": None,
                "html": "<<var:test_var0>>",
                "id": None,
                "tag": None,
                "treat_as_regex": None,
            },
        ),
        (
            "get_attributes_from_list",
            {"attr": "href", "elements": "<<var:test_var0>>"},
        ),
        (
            "html_view_slice",
            {"elements": "<<var:test_var0>>", "end": 10, "start": 0},
        ),
        ("html_full_view", {"elements": "<<var:test_var0>>", "nth_element": 0}),
        (
            "terminate",
            {"output_str_0": "Test termination with sample output."},
        ),
    ]


def test_models_names() -> None:
    assert (
        get_model_from_provider(
            provider_name="openai", model_name="openai:gpt-4o"
        ).config.model_name
        == "gpt-4o"
    )


def test_model_names_incorrect() -> None:
    with pytest.raises(ValueError, match="Unknown provider name: anthropic"):
        _ = get_model_from_provider(provider_name="anthropic")  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]


def test_get_model_from_name() -> None:
    assert get_model_from_name("openai:gpt-4o").config.model_name == "gpt-4o"


def test_get_model_from_unclean_name() -> None:
    assert get_model_from_name("gpt4").config.model_name == "gpt-4"


def test_get_model_from_incorrect_name_fails() -> None:
    with pytest.raises(ValueError, match="Unknown model name: m0d3l"):
        _ = get_model_from_name("m0d3l")


def test_ai_prompt_from_str() -> None:
    prompt = AIPrompt("Just give me a number")
    assert prompt.messages == [
        UserAIMessage(content="Just give me a number", role="user")
    ]
    assert prompt.tools is None


def test_ai_prompt_from_list_of_messages() -> None:
    prompt = AIPrompt(
        messages=[UserAIMessage(content="Just give me a number", role="user")]
    )
    assert prompt.messages == [
        UserAIMessage(content="Just give me a number", role="user")
    ]
    assert prompt.tools is None


def test_ai_prompt_with_both_str_and_list_of_messages() -> None:
    with pytest.raises(
        ValueError, match=r"Cannot pass both a prompt and a list of messages."
    ):
        _ = AIPrompt(  # type: ignore[call-overload] # pyright: ignore[reportCallIssue]
            user_prompt="Just give me a number",
            messages=[
                UserAIMessage(content="Just give me a number", role="user")
            ],  # pyright: ignore[reportArgumentType]
        )


def test_ai_prompt_with_neither_str_nor_list_of_messages() -> None:
    prompt = AIPrompt()
    assert prompt.messages == []
    assert prompt.tools is None


def test_ai_prompt_with_list_of_actions_and_list_of_tools() -> None:
    with pytest.raises(
        ValueError,
        match=r"Cannot pass both a list of actions and a list of tools.",
    ):
        _ = AIPrompt("hey", actions=[], tools=[])  # type: ignore[call-overload]  # pyright: ignore[reportCallIssue, reportArgumentType]


def test_new_openai_model_with_same_client() -> None:
    model = OpenAIModel()
    model_with_same_client = OpenAIModel(
        client=model.client,
        model_name="o1-preview",
    )
    assert model.client == model_with_same_client.client
    assert model_with_same_client.config.model_name == "o1-preview"
    assert model.config.model_name == "gpt-4o"


def test_new_openai_model_with_no_client_passed_and_get_default_anyway() -> (
    None
):
    model = OpenAIModel()
    model_with_same_client = OpenAIModel(
        model_name="o1-preview",
        get_default_client_if_not_given=True,
    )
    assert model.client is not None
    assert model_with_same_client.client is not None
    assert model_with_same_client.config.model_name == "o1-preview"
    assert model.config.model_name == "gpt-4o"


def test_new_openai_model_with_no_client_at_all() -> None:
    model = OpenAIModel()
    model_with_same_client = OpenAIModel(
        model_name="o1-preview",
        get_default_client_if_not_given=False,
    )
    assert model.client is not None
    assert model_with_same_client.client is None
    assert model_with_same_client.config.model_name == "o1-preview"
    assert model.config.model_name == "gpt-4o"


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


def test_copy_with_config() -> None:
    model = OpenAIModel()
    model_with_same_client = model.copy_with_new_config(
        config=OpenAIModelConfig(model_name="gpt-4o-mini")
    )
    assert model_with_same_client.config.model_name == "gpt-4o-mini"
    assert model.config.model_name == "gpt-4o"
    assert model.client == model_with_same_client.client


def test_ai_prompt_to_markdown() -> None:
    assert ai_prompt_xxl.to_markdown() == ai_prompt_xxl_to_markdown


def test_ai_prompt_all_text() -> None:
    assert ai_prompt_xxl.all_text == ai_prompt_xxl_all_text


def test_ai_response_to_markdown() -> None:
    assert ai_response_xxl.to_markdown() == ai_response_xxl_to_markdown


def test_ai_response_all_text() -> None:
    assert ai_response_xxl.all_text == ai_response_xxl_all_text


def test_ai_response_cost() -> None:
    assert ai_response_xxl.cost == -1


def test_completion_cost() -> None:
    completion_usage = CompletionUsage(
        model_name="gpt-4o",
        prompt_tokens=101,
        completion_tokens=102,
        total_tokens=203,
    )
    assert completion_usage.cost == (
        prices_dict["gpt-4o"]["completion_1m"] * 102 / 1_000_000
        + prices_dict["gpt-4o"]["prompt_1m"] * 101 / 1_000_000
    )


def test_completion_cost_with_model_name_not_in_prices_dict() -> None:
    completion_usage = CompletionUsage(
        model_name="gpt-6o-mini",
        prompt_tokens=101,
        completion_tokens=102,
        total_tokens=203,
    )
    assert completion_usage.cost == -1


def test_completion_cost_with_model_none() -> None:
    completion_usage = CompletionUsage(
        model_name=None,
        prompt_tokens=101,
        completion_tokens=102,
        total_tokens=203,
    )
    assert completion_usage.cost == -1
