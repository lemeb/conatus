"""Test the inputs and outputs of the models."""

# Fine to use the __radd__ operator here
# ruff: noqa: PLC2801
# Fine to use _check_if_right_side_message_is_a_continuation here
# pyright: reportPrivateUsage=false

import json
import sys
from copy import deepcopy
from dataclasses import dataclass
from typing import TYPE_CHECKING, Annotated, cast

import pytest
from pydantic import BaseModel

from conatus._types import ParamType
from conatus.actions.decorators import action
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from conatus.models.inputs_outputs.common import (
    merge_str_none_args as merge_str_none,
)
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    IncompleteAssistantAIMessageContentReasoningPart,
    IncompleteAssistantAIMessageContentRefusalPart,
    IncompleteAssistantAIMessageContentTextPart,
    IncompleteAssistantAIMessageContentToolCallPart,
    UserAIMessageContentImagePart,
    UserAIMessageContentPart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AssistantAIMessage,
    IncompleteAssistantAIMessage,
    SystemAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, AIToolSpecification
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
    CUDrag,
    CUKeypress,
    CUKeypressHold,
    CUScroll,
    IncompleteAIToolCall,
)
from conatus.models.inputs_outputs.usage import CompletionUsage
from conatus.models.open_ai.cc_conversion import (
    OpenAIChatCompletionConverters as OAICCConverters,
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
    mock_response_with_tool_calls_after_processing,
    mock_response_with_tool_calls_tool_responses,
    openai_mock_response_with_tool_calls_cc,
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
    from conatus.utils.common_types import JSONType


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


###############################################################################
# TO MARKDOWN
###############################################################################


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
# COST CALCULATION
###############################################################################


def test_completion_cost() -> None:
    completion_usage = CompletionUsage(
        model_name="gpt-4o",
        prompt_tokens=101,
        completion_tokens=102,
        total_tokens=203,
    )
    assert completion_usage.cost == (
        (2.5 * 101) / 1_000_000 + (10.0 * 102) / 1_000_000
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


###############################################################################
# CONVERSION OF TOOL CALL ARGUMENTS
###############################################################################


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
    arguments: dict[str, JSONType] = {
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


###############################################################################
# PROMPT CREATION
###############################################################################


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
        user="what is the sum of 2222 and 3828?",
        actions=[add_two_numbers],
    )
    assert prompt.messages == [
        UserAIMessage(content="what is the sum of 2222 and 3828?", role="user"),
    ]
    example_tool_spec = AIToolSpecification(
        name="test_prompt_easy_init-<locals>-add_two_numbers",
        json_schema_pydantic_model=(
            generate_pydantic_json_schema_model(
                function_info=add_two_numbers.function_info,
                use_test_variables_if_none=False,
            )
        ),
        strict_mode=True,
    )
    assert prompt.tools is not None
    tool = next(iter(prompt.tools))
    assert tool.name == example_tool_spec.name
    assert (
        cast("BaseModel", tool.json_schema_pydantic_model).model_json_schema()
        == cast(
            "BaseModel", example_tool_spec.json_schema_pydantic_model
        ).model_json_schema()
    )
    assert tool.strict_mode == example_tool_spec.strict_mode


def test_prompt_easy_init_with_system_message() -> None:
    prompt = AIPrompt(
        system="Use the tools if necessary",
        user="what is the sum of 2222 and 3828?",
    )
    assert prompt.messages == [
        UserAIMessage(content="what is the sum of 2222 and 3828?", role="user"),
    ]
    assert prompt.system_message == SystemAIMessage(
        content="Use the tools if necessary",
        role="system",
    )
    assert prompt.tools is None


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
        ValueError,
        match=(r"Cannot pass both a `messages` argument and a `user` argument"),
    ):
        _ = AIPrompt(  # type: ignore[call-overload] # pyright: ignore[reportCallIssue]
            user="Just give me a number",
            messages=[
                UserAIMessage(content="Just give me a number", role="user")
            ],  # pyright: ignore[reportArgumentType]
        )


def test_ai_prompt_with_neither_str_nor_list_of_messages() -> None:
    prompt = AIPrompt()
    assert prompt.messages == []
    assert prompt.tools is None


def test_ai_prompt_with_list_of_actions_and_list_of_tools() -> None:
    prompt = AIPrompt("hey", actions=[], tools=[])
    assert prompt.messages == [UserAIMessage(content="hey", role="user")]
    assert prompt.tools == []


def test_ai_prompt_with_new_messages_but_no_previous_messages_or_id() -> None:
    with pytest.raises(
        ValueError,
        match=(
            r"Passing a `new_messages` argument implies passing a "
            r"`previous_messages` or `previous_messages_id` argument\."
        ),
    ):
        _ = AIPrompt(  # type: ignore[call-overload] # pyright: ignore[reportCallIssue]
            new_messages=[UserAIMessage(content="test", role="user")],
        )


def test_ai_prompt_with_new_messages_and_previous_messages() -> None:
    """Test that providing new_messages + previous_messages works correctly."""
    previous_messages = [UserAIMessage(content="previous", role="user")]
    new_messages = [UserAIMessage(content="new", role="user")]

    prompt = AIPrompt(
        previous_messages=previous_messages,
        new_messages=new_messages,
    )

    assert prompt.previous_messages == previous_messages
    assert prompt.new_messages == new_messages
    assert prompt.previous_messages_id is None


def test_ai_prompt_with_new_messages_and_previous_messages_id() -> None:
    """Test that giving new_messages + previous_messages_id works correctly."""
    new_messages = [UserAIMessage(content="new", role="user")]
    previous_messages_id = "test_id"

    prompt = AIPrompt(
        previous_messages_id=previous_messages_id,
        new_messages=new_messages,
    )

    assert prompt.previous_messages is None
    assert prompt.new_messages == new_messages
    assert prompt.previous_messages_id == previous_messages_id


def test_ai_prompt_with_new_messages_and_both_previous() -> None:
    previous_messages = [UserAIMessage(content="previous", role="user")]
    new_messages = [UserAIMessage(content="new", role="user")]
    previous_messages_id = "test_id"

    prompt = AIPrompt(
        previous_messages=previous_messages,
        previous_messages_id=previous_messages_id,
        new_messages=new_messages,
    )

    assert prompt.previous_messages == previous_messages
    assert prompt.new_messages == new_messages
    assert prompt.previous_messages_id == previous_messages_id


###############################################################################
# IMAGE CONTENT REMOVAL
###############################################################################


def test_remove_image_content_parts_with_no_images() -> None:
    """Test that messages without image content are returned unchanged."""
    messages: list[UserAIMessage | AssistantAIMessage] = [
        UserAIMessage(content="text only", role="user"),
        AssistantAIMessage.from_text("assistant message"),
        UserAIMessage(content="more text", role="user"),
    ]

    filtered = AIPrompt.remove_image_content_parts(messages)
    assert filtered == messages


def test_remove_image_content_parts_with_image_parts() -> None:
    """Test that image content parts are removed from messages."""
    image_part = UserAIMessageContentImagePart(
        image_data="http://example.com/image.jpg",
        is_base64=False,
    )
    text_part = UserAIMessageContentTextPart(text="some text")

    messages: list[UserAIMessage | AssistantAIMessage] = [
        UserAIMessage(content=[text_part, image_part], role="user"),
        AssistantAIMessage.from_text("assistant message"),
    ]

    filtered = AIPrompt.remove_image_content_parts(messages)
    assert len(filtered) == 1 + 1
    assert isinstance(filtered[0], UserAIMessage)
    assert isinstance(filtered[0].content, list)
    assert len(filtered[0].content) == 1
    assert filtered[0].content[0] == text_part
    assert filtered[1] == messages[1]


def test_remove_image_content_parts_with_linked_to_image() -> None:
    """Test that text parts linked to images are removed."""
    text_part = UserAIMessageContentTextPart(text="some text")
    linked_text_part = UserAIMessageContentTextPart(
        text="linked text",
        linked_to_image=True,
    )

    messages = [
        UserAIMessage(content=[text_part, linked_text_part], role="user"),
    ]

    filtered = AIPrompt.remove_image_content_parts(messages)
    assert len(filtered) == 1
    assert isinstance(filtered[0], UserAIMessage)
    assert isinstance(filtered[0].content, list)
    assert len(filtered[0].content) == 1
    assert filtered[0].content[0] == text_part


def test_remove_image_content_parts_with_empty_content() -> None:
    """Test that messages with empty content after filtering are removed."""
    image_part = UserAIMessageContentImagePart(
        image_data="http://example.com/image.jpg",
        is_base64=False,
    )

    messages: list[UserAIMessage | AssistantAIMessage] = [
        UserAIMessage(content=[image_part], role="user"),
        AssistantAIMessage.from_text("assistant message"),
    ]

    filtered = AIPrompt.remove_image_content_parts(messages)
    assert len(filtered) == 1
    assert filtered[0] == messages[1]


def test_remove_image_content_parts_with_string_content() -> None:
    """Test that messages with string content are handled correctly."""
    messages = [
        UserAIMessage(content="string content", role="user"),
        UserAIMessage(
            content=[UserAIMessageContentTextPart(text="list content")],
            role="user",
        ),
    ]

    filtered = AIPrompt.remove_image_content_parts(messages)
    assert filtered == messages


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
# ADDITION OF VARIOUS DATA STRUCTURES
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


def test_merge_str_none() -> None:
    """Test the merge_str_none method."""
    assert merge_str_none(left="hello", right=None) == "hello"
    assert merge_str_none(left=None, right="world") == "world"
    assert merge_str_none(left=None, right=None) is None
    assert merge_str_none(left="hello", right="world") == "helloworld"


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


###############################################################################
# EXTRACTION OF CODE SNIPPETS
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
# PROPERTIES OF VARIOUS DATA STRUCTURES
###############################################################################


def test_ai_response_messages_sent_property() -> None:
    assert ai_response_xxl.messages_sent == ai_prompt_xxl.messages


def test_maybe_system_message_is_none() -> None:
    assert original_prompt_no_tool_calls.system_message_as_str is None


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


###############################################################################
# SCHEMA OBJECTS
###############################################################################


@dataclass
class CoffeeShopMenuItemDC:
    name: str
    price: float


coffee_shop_item_dataclass = CoffeeShopMenuItemDC(name="latte", price=3.5)


class CoffeeShopMenuItemTypedDict(TypedDict):
    name: str
    price: float


coffee_shop_item_typeddict: CoffeeShopMenuItemTypedDict = {
    "name": "latte",
    "price": 3.5,
}


class CoffeeShopMenuItemBaseModel(BaseModel):
    name: str
    price: float


coffee_shop_item_base_model = CoffeeShopMenuItemBaseModel(
    name="latte", price=3.5
)


@pytest.mark.parametrize(
    ("coffee_shop_type", "expected_item"),
    [
        pytest.param(
            CoffeeShopMenuItemDC, coffee_shop_item_dataclass, id="dataclass"
        ),
        pytest.param(
            CoffeeShopMenuItemTypedDict,
            coffee_shop_item_typeddict,
            id="typed_dict",
        ),
        pytest.param(
            CoffeeShopMenuItemBaseModel,
            coffee_shop_item_base_model,
            id="base_model",
        ),
    ],
)
def test_schema_object_conversion(
    coffee_shop_type: type, expected_item: ParamType
) -> None:
    prompt: AIPrompt = AIPrompt(
        user="Generate a menu item",
        output_schema=coffee_shop_type,
    )
    valid_responses: list[AssistantAIMessage] = [
        # Valid JSON as text
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text='{"name": "latte", "price": 3.5}',
                ),
            ],
        ),
        # Valid JSON with text indented, why not
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text='{"name":\n "latte",\n "price": 3.5}',
                ),
            ],
        ),
        # Valid JSON as multiple text parts
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text="{'name': 'latte',",
                ),
                AssistantAIMessageContentTextPart(
                    text='"price": 3.5}',
                ),
            ],
        ),
        # Valid JSON as tool call
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        name="name_should_not_matter",
                        returned_arguments='{"name": "latte", "price": 3.5}',
                        could_be_structured_output=True,
                    ),
                )
            ],
        ),
    ]
    invalid_responses: list[AssistantAIMessage] = [
        # Invalid JSON as text
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text='{"item": "latte", "price": "3.5"}',
                ),
            ],
        ),
        # Valid JSON, but tool call is not structured output
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        name="name_should_not_matter",
                        returned_arguments='{"name": "latte", "price": 3.5}',
                        could_be_structured_output=False,
                    ),
                )
            ],
        ),
    ]
    for valid_response in valid_responses:
        response: AIResponse = AIResponse(
            prompt=prompt,
            message_received=valid_response,
        )
        assert response.structured_output == expected_item

    for invalid_response in invalid_responses:
        response2: AIResponse = AIResponse(
            prompt=prompt,
            message_received=invalid_response,
        )
        assert response2.structured_output is None


@pytest.mark.parametrize(
    ("coffee_shop_type", "expected_item"),
    [
        pytest.param(
            list[CoffeeShopMenuItemDC],
            [coffee_shop_item_dataclass],
            id="dataclass",
        ),
        pytest.param(
            list[CoffeeShopMenuItemTypedDict],
            [coffee_shop_item_typeddict],
            id="typed_dict",
        ),
        pytest.param(
            list[CoffeeShopMenuItemBaseModel],
            [coffee_shop_item_base_model],
            id="base_model",
        ),
    ],
)
def test_schema_list_conversion(
    coffee_shop_type: type, expected_item: ParamType
) -> None:
    prompt: AIPrompt = AIPrompt(
        user="Generate a menu item",
        output_schema=coffee_shop_type,
    )
    valid_responses: list[AssistantAIMessage] = [
        # Valid JSON as text
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text='{"item":[{"name": "latte", "price": 3.5}]}',
                ),
            ],
        ),
        # Valid JSON with text indented, why not
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text='{"item":\n[{"name":\n "latte",\n "price": 3.5}]}',
                ),
            ],
        ),
        # Valid JSON as multiple text parts
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text="{'item': [{'name': 'latte', ",
                ),
                AssistantAIMessageContentTextPart(
                    text="'price': 3.5}]}",
                ),
            ],
        ),
        # Valid JSON as tool call
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        name="name_should_not_matter",
                        returned_arguments=(
                            '{"item":[{"name": "latte", "price": 3.5}]}'
                        ),
                        could_be_structured_output=True,
                    )
                )
            ],
        ),
    ]
    for valid_response in valid_responses:
        response: AIResponse = AIResponse(
            prompt=prompt,
            message_received=valid_response,
        )
        assert response.structured_output is None

    for valid_response in valid_responses:
        response2: AIResponse = AIResponse(
            prompt=prompt,
            message_received=valid_response,
            output_schema_was_converted_to_item_object=True,
        )
        assert response2.structured_output == expected_item


def test_schema_none_conversion() -> None:
    prompt: AIPrompt = AIPrompt(  # type: ignore[call-overload]
        user="Generate a menu item",
        output_schema=Annotated[None, "hey"],  # pyright: ignore[reportArgumentType]
    )
    msg = AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text='{"item": null}',
            ),
        ],
    )
    response: AIResponse = AIResponse(
        prompt=prompt,
        message_received=msg,
        output_schema_was_converted_to_item_object=True,
    )
    assert response.structured_output is None


def test_schema_none_conversion_with_text_null_fails() -> None:
    prompt: AIPrompt = AIPrompt(  # type: ignore[call-overload]
        user="Generate a menu item",
        output_schema=Annotated[None, "hey"],  # pyright: ignore[reportArgumentType]
    )
    msg2 = AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text="null",
            ),
        ],
    )
    with pytest.raises(
        ValueError, match="The structured output was None after validation"
    ):
        _ = AIResponse(
            prompt=prompt,
            message_received=msg2,
            output_schema_was_converted_to_item_object=False,
        )


def test_schema_primitive_conversion() -> None:
    prompt: AIPrompt[int] = AIPrompt[int](  # type: ignore[call-overload]
        user="Generate a menu item",
        output_schema=Annotated[int, "hey"],  # pyright: ignore[reportArgumentType]
    )
    number = 2
    msg = AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text='{"item":' + str(number) + "}",
            ),
        ],
    )
    response: AIResponse[int] = AIResponse(
        prompt=prompt,
        message_received=msg,
        output_schema_was_converted_to_item_object=True,
    )
    assert response.structured_output == number

    msg2 = AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text=str(number),
            ),
        ],
    )
    response2: AIResponse[int] = AIResponse(
        prompt=prompt,
        message_received=msg2,
        output_schema_was_converted_to_item_object=False,
    )
    assert response2.structured_output == number


###############################################################################
# AI TOOL SPECIFICATION EQUALITY
###############################################################################


def test_ai_tool_specification_equality() -> None:
    """Test AIToolSpecification.__eq__."""

    # Create a simple Pydantic model for testing
    class TestModel(BaseModel):
        field1: str
        field2: int

    # Create another model with same structure
    class TestModel2(BaseModel):
        field1: str
        field2: int

    # Create another model with different structure
    class DifferentModel(BaseModel):
        field1: str
        field3: bool

    # Test equal specifications
    spec1 = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=TestModel,
        strict_mode=True,
    )
    spec2 = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=TestModel,
        strict_mode=True,
    )
    assert spec1 == spec2

    # Test different names
    spec3 = AIToolSpecification(
        name="different_tool",
        json_schema_pydantic_model=TestModel,
        strict_mode=True,
    )
    assert spec1 != spec3

    # Test different strict_mode
    spec4 = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=TestModel,
        strict_mode=False,
    )
    assert spec1 != spec4

    # Test different models with same structure
    # Still no because the 'title' is different
    spec5 = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=TestModel2,
        strict_mode=True,
    )
    assert spec1 != spec5  # Should be equal since models have same structure

    # Test different models with different structure
    spec6 = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=DifferentModel,
        strict_mode=True,
    )
    assert spec1 != spec6

    # Test comparison with non-AIToolSpecification
    assert spec1 != "not a tool spec"
    assert spec1 != 1


###############################################################################
# AI PROMPT EQUALITY
###############################################################################


def test_ai_prompt_equality() -> None:
    """Test that two AIPrompts with same messages and tools are equal."""
    # Create two identical prompts with messages
    message1 = UserAIMessage(content="Hello")
    message2 = UserAIMessage(content="World")
    prompt1 = AIPrompt(messages=[message1, message2])
    prompt2 = AIPrompt(messages=[message1, message2])
    assert prompt1 == prompt2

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
    assert prompt3 == prompt4

    # Test inequality with different messages
    prompt5 = AIPrompt(messages=[message1])
    assert prompt1 != prompt5

    # Test inequality with different tools
    prompt6 = AIPrompt(messages=[message1], tools=[])
    assert prompt3 != prompt6

    # Test inequality with non-AIPrompt object
    assert prompt1 != "not a prompt"
