"""Common interface for AI prompts."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import (
    TYPE_CHECKING,
    cast,
    overload,
    override,
)

from conatus.models.inputs_outputs.content_parts import (
    UserAIMessageContentImagePart,
    UserAIMessageContentPart,
)
from conatus.models.inputs_outputs.messages import (
    AIMessage,
    DeveloperAIMessage,
    SystemAIMessage,
    UserAIMessage,
)

if sys.version_info >= (3, 12):
    pass
else:  # pragma: no cover
    pass  # pyright: ignore[reportUnreachable]

if sys.version_info >= (3, 11):
    pass
else:  # pragma: no cover
    pass  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections.abc import Iterable

    from pydantic import BaseModel
    from pydantic._internal._model_construction import ModelMetaclass

    from conatus.actions.action import Action
    from conatus.models.inputs_outputs.tool_calls import ComputerUseConfig


@dataclass(frozen=True)
class AIToolSpecification:
    """Tool specification to be passed to the AI."""

    name: str
    """The name of the tool."""

    strict_mode: bool
    """Whether the tool can be represented through a strict JSON schema mode."""

    json_schema_pydantic_model: ModelMetaclass
    """The JSON schema of the tool, which is a Pydantic model."""


class AIPrompt:
    """Standardized structure for the AI prompt.

    To facilitate its usage, you can initialize it with just a string (which
    will be interpreted as a user prompt), optionally with a list of
    [`Action`][conatus.actions.Action] instances, and/or a list of
    [`AIToolSpecification`][conatus.models.inputs_outputs.prompt.AIToolSpecification]
    instances. Look at the documentation below for more information.

    You can also initialize it like a dataclass, with the following fields:

    1. `messages`: A list of [`AIMessage`
        ][conatus.models.inputs_outputs.messages.AIMessage] instances.
    2. `tools`: A list of [`AIToolSpecification`
        ][conatus.models.inputs_outputs.prompt.AIToolSpecification] instances.

    If you do it that way, however, you need to ensure that the following
    conditions are met:

    * The system / developer prompt needs to be in the [`messages`
      ][conatus.models.inputs_outputs.prompt.AIPrompt] field, as it
      will be retrieved from there.
    * Most AI providers require a [`ToolResponseAIMessage`
      ][conatus.models.inputs_outputs.messages.ToolResponseAIMessage] to be
      present after every time the AI calls a tool.
    * The `tools` field is optional, but if provided, it needs to be a list of
      [`AIToolSpecification`
      ][conatus.models.inputs_outputs.prompt.AIToolSpecification], which
      requires a [`json_schema_pydantic_model`
      ][conatus.models.inputs_outputs.prompt.AIToolSpecification.json_schema_pydantic_model]
      to be provided. That last property needs to be a Pydantic model _class_,
      not an instance. In general, your safest bet is to use the [`action`
      ][conatus.actions.action] decorator over your function, and then
      retrieve the Pydantic model from the [`json_schema_pydantic_model`
      ][conatus.actions.action.Action.json_schema_pydantic_model] property.

    Note also the [`maybe_developer_prompt`
    ][conatus.models.inputs_outputs.prompt.AIPrompt.maybe_developer_prompt]
    property, which concatenates all the developer (or system) messages and
    returns the result.

    Attributes:
        messages: The messages for the AI prompt.
        tools: The tools for the AI prompt.
        computer_use_config: The configuration for the computer use mode. <br/>
            If this attribute is None, you should assume that the AI prompt
            does not support the computer use mode.
        previous_response_id: The ID of the last response. Some AI providers
            like to have this ID in order to link to previous responses.
    """

    messages: Iterable[AIMessage]
    tools: Iterable[AIToolSpecification] | None
    computer_use_config: ComputerUseConfig | None
    previous_response_id: str | None

    @overload
    def __init__(
        self,
        user_prompt: None = None,
        *,
        developer_prompt: None = None,
        messages: Iterable[AIMessage],
        tools: Iterable[AIToolSpecification] | None = None,
        actions: None = None,
        computer_use_config: ComputerUseConfig | None = None,
        previous_response_id: str | None = None,
    ) -> None: ...

    @overload
    def __init__(
        self,
        user_prompt: str,
        *,
        developer_prompt: str | None = None,
        messages: None = None,
        tools: Iterable[AIToolSpecification] | None = None,
        actions: None = None,
        computer_use_config: ComputerUseConfig | None = None,
        previous_response_id: str | None = None,
    ) -> None: ...

    @overload
    def __init__(
        self,
        user_prompt: str,
        *,
        developer_prompt: str | None = None,
        messages: None = None,
        tools: None = None,
        actions: Iterable[Action] | None = None,
        computer_use_config: ComputerUseConfig | None = None,
        previous_response_id: str | None = None,
    ) -> None: ...

    @overload
    def __init__(self) -> None: ...

    def __init__(
        self,
        user_prompt: str | None = None,
        *,
        developer_prompt: str | None = None,
        messages: Iterable[AIMessage] | None = None,
        tools: Iterable[AIToolSpecification] | None = None,
        actions: Iterable[Action] | None = None,
        computer_use_config: ComputerUseConfig | None = None,
        previous_response_id: str | None = None,
    ) -> None:
        """Initialize the AI prompt.

        There are three ways to initialize the AI prompt:

        1. Explicitly pass `messages` and `tools`. This is the "canonical"
            way to initialize the AI prompt, since it mirrors the attributes
            of this class.
        2. Pass a string to `user_prompt`, and optionally either a list of
            [`Action`][conatus.actions.Action] instances, or a list of
            [`AIToolSpecification`
            ][conatus.models.inputs_outputs.prompt.AIToolSpecification]
            instances. (The former will be converted to the latter.) A
            developer prompt can also be passed in the `developer_prompt`
            argument.

        # Examples

        ## Initialize from a simple string

        ```python
        from conatus import AIPrompt
        from conatus.models import OpenAIModel

        prompt = AIPrompt(
            "What did Kurt Gödel say about the US Constitution?"
        )
        # And now you can do something like this:
        # response = OpenAIModel().call(prompt)
        ```

        ## Initialize from a list of messages

        ```python
        from conatus import AIPrompt
        from conatus.models import OpenAIModel
        from conatus.models.inputs_outputs.messages import (
            SystemAIMessage,
            UserAIMessage,
            AssistantAIMessage,
        )

        prompt = AIPrompt(
            messages=[
                SystemAIMessage(content="You answer very tersely."),
                UserAIMessage(content="quick, give me a number"),
                AssistantAIMessage(content="1234"),
            ]
        )
        # and now you can do something like this:
        # response = OpenAIModel().call(prompt)
        ```

        ## Initialize from a list of actions

        ```python
        from conatus import action, AIPrompt
        from conatus.models import OpenAIModel

        @action
        def add_two_numbers(a: int, b: int) -> int:
            return a + b

        prompt = AIPrompt(
            user_prompt="what is the sum of 2222 and 3828?",
            developer_prompt="Use the tools if necessary",
            actions=[add_two_numbers],
        )

        # and now you can do something like this:
        # response = OpenAIModel().call(prompt)
        ```

        Args:
            user_prompt: The user prompt. Note that if you also pass a list of
                `messages`, a [`ValueError`][ValueError] will be raised.
            developer_prompt: The developer (or system) prompt. Note that it
                will be ignored if `messages` is also passed.
            messages: The messages.
            tools: The tools.
            actions: The actions.
            computer_use_config: The configuration for the computer use mode.
            previous_response_id: The ID of the last response.

        Raises:
            ValueError: If both a prompt and a list of messages are passed,
                if neither a prompt nor a list of messages are passed, or if
                both a list of actions and a list of tools are passed.
        """
        # Disambiguate between prompt and messages
        if user_prompt is not None and messages is not None:
            msg = (
                "Cannot pass both a prompt and a list of messages. Please pass "
                "either a list of messages, or a prompt, but not both."
            )
            raise ValueError(msg)
        if user_prompt is not None:
            messages = [UserAIMessage(content=user_prompt, role="user")]
            if developer_prompt is not None:
                messages = [
                    DeveloperAIMessage(
                        content=developer_prompt, role="developer"
                    ),
                    *messages,
                ]
        messages = messages or cast("Iterable[AIMessage]", [])

        # Disambiguate between actions and tools
        if actions is not None and tools is not None:
            msg = (
                "Cannot pass both a list of actions and a list of tools. Please"
                " pass either a list of actions, or a list of tools, but not "
                "both."
            )
            raise ValueError(msg)
        if actions is not None:
            tools = [
                AIToolSpecification(
                    name=action.name,
                    json_schema_pydantic_model=(
                        action.json_schema_pydantic_model
                    ),
                    strict_mode=action.strict_mode,
                )
                for action in actions
            ]
        self.messages = messages
        self.tools = tools
        self.computer_use_config = computer_use_config
        self.previous_response_id = previous_response_id

    @property
    def maybe_developer_prompt(self) -> str | None:
        """The developer (or system) prompt for the AI prompt.

        We concatenate all the developer (or system) messages and return the
        result.

        Returns:
            The developer (or system) prompt for the AI prompt, or `None` if it
                is not present.
        """
        developer_prompts: list[str] = [
            message.content
            for message in self.messages
            if isinstance(message, DeveloperAIMessage | SystemAIMessage)
        ]
        return (
            "\n".join(developer_prompts) if len(developer_prompts) > 0 else None
        )

    @property
    def all_text(self) -> str:
        """Get all the text from the AI prompt.

        Returns:
            The text from the AI prompt.
        """
        return "\n".join(
            message.all_text
            for message in self.messages
            if message.all_text is not None
        )

    def tools_to_markdown(self) -> str:
        """Get the tools of the AI prompt in markdown format.

        Returns:
            The tools of the AI prompt in markdown format.
        """
        if self.tools is None:
            return ""
        return "\n\n## Tools\n\n" + "\n".join(
            f"### {tool.name}\n\n```json\n"
            + str(
                cast(  # pyright: ignore[reportInvalidCast]
                    "BaseModel", tool.json_schema_pydantic_model
                ).model_json_schema()
            )
            + "\n```\n\n"
            for tool in self.tools
        )

    def to_markdown(self) -> str:
        """Get the text of the AI prompt.

        The expected output is a markdown formatted string, with the
        following structure:

        ```txt
        # AI prompt

        ## Developer message
        <text>
        ...

        ## User message
        <text>
        ...
        ```

        Returns:
            The text of the AI prompt.
        """
        return (
            "# AI prompt\n\n"
            f"{'\n\n'.join(message.to_markdown() for message in self.messages)}"
            + self.tools_to_markdown()
        )

    def messages_without_image_content_parts(self) -> list[AIMessage]:
        """Remove the image content parts from the messages.

        Returns:
            The list of messages without image content parts.
        """
        messages: list[AIMessage] = []
        for message in self.messages:
            # We only care about situations where the message is a user message
            # with content parts.
            if not isinstance(message, UserAIMessage) or isinstance(
                message.content, str
            ):
                messages.append(message)
            else:
                # We skip the image content parts or text parts that are linked
                # to an image.
                content_parts: list[UserAIMessageContentPart] = [
                    content_part
                    for content_part in message.content
                    if not (
                        isinstance(content_part, UserAIMessageContentImagePart)
                        or content_part.linked_to_image
                    )
                ]
                if len(content_parts) > 0:
                    messages.append(
                        UserAIMessage(content=content_parts, role=message.role)
                    )
        return messages

    @override
    def __eq__(self, value: object, /) -> bool:
        if not isinstance(value, AIPrompt):
            return False
        return self.messages == value.messages and self.tools == value.tools

    @override
    def __hash__(self) -> int:
        h = 0
        for message in self.messages:
            h ^= hash(message)
        if self.tools is not None:
            for tools in self.tools:
                h ^= hash(tools.name)
        return h
