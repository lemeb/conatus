"""Test the creation of AIPrompt instances."""

from typing import TYPE_CHECKING, cast

import pytest

from conatus.actions.decorators import action
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from conatus.models.inputs_outputs.messages import (
    SystemAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, AIToolSpecification

if TYPE_CHECKING:
    from pydantic import BaseModel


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
