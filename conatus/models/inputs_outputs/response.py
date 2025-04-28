"""Common interface for AI responses."""
# pyright: reportImportCycles=false
# Fine to override __add__ with the subtype
# pyright: reportIncompatibleMethodOverride=false

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from typing import (
    TYPE_CHECKING,
    Generic,
    Literal,
    cast,
)

from pydantic import TypeAdapter
from pydantic_core import ValidationError

from conatus.models.inputs_outputs.common import Incomplete
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
)
from conatus.models.inputs_outputs.messages import (
    AIMessage,
    AssistantAIMessage,
    ConversationAIMessage,
    IncompleteAssistantAIMessage,
    ToolResponseAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, OutputSchemaType
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
    ComputerUseAction,
    try_parse_json_arguments,
)
from conatus.utils.common_processing import extract_code_blocks

if sys.version_info >= (3, 12):
    from typing import TypedDict, override
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
        override,
    )

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections.abc import Iterable

    from conatus.models.inputs_outputs.usage import CompletionUsage
    from conatus.utils.common_types import JSONType


FinishReasons = Literal[
    "stop",
    "length",
    "tool_calls",
    "content_filter",
]
"""Possible reasons for a model to finish generating tokens.

The precise wording varies from provider to provider, so this is meant to be
a common interface.
"""


@dataclass
class AIResponse(Generic[OutputSchemaType]):
    """Base structure for the AI response.

    This is the data structure meant for later processing.

    Note the [`new_conversation_history`
    ][conatus.models.inputs_outputs.response.AIResponse.new_conversation_history]
    method, which adds the [`message_received`
    ][conatus.models.inputs_outputs.response.AIResponse.message_received] to the
    [`messages_sent`
    ][conatus.models.inputs_outputs.response.AIResponse.messages_sent] field.
    """

    prompt: AIPrompt[OutputSchemaType]
    """The prompt that was used to create the response.

    This is the same as the [`AIPrompt.prompt`
    ][conatus.models.inputs_outputs.prompt.AIPrompt] field in the
    [`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt] that was
    used to create the response. This is purely a convenience property.
    """

    message_received: AssistantAIMessage
    """The message received from the AI.

    Note that, for now, we only pick one 'choice' from the AI response. Some
    APIs offer the ability to look at multiple choices, but we do not support
    that yet.
    """

    structured_output: OutputSchemaType | None = None
    """The structured output of the AI response, if any.

    It can have three possible values:

    * [`None`][None]: No structured output was found.
    * [`OutputSchemaType`
      ][conatus.models.inputs_outputs.prompt.OutputSchemaType]:
      The structured output was found in the text of the message received.
    * [`str`][str]: No output schema was provided, so we just return the text
      of the message received.

    If you want to get a result without that returns either the structured
    output or the text of the message received, you can use the [`result`
    ][conatus.models.inputs_outputs.response.AIResponse.result] property.
    """

    finish_reason: FinishReasons | None = None
    """The reason the model stopped generating tokens."""

    usage: CompletionUsage | None = None
    """The usage statistics of the AI response."""

    uid: str | None = None
    """The unique identifier of the AI response, as given by the AI provider."""

    output_schema_was_converted_to_item_object: bool = False
    """Whether the output schema was converted to an item object."""

    def __post_init__(self: AIResponse[OutputSchemaType]) -> None:
        """Post-initialization hook.

        This is where we validate the structured output.

        Raises:
            ValueError: If the structured output is `None` after validation.
                This should not happen.
        """
        # No output schema, the structured output is the text of the message
        # received.
        if self.prompt.output_schema is None:
            self.structured_output = cast(
                "OutputSchemaType", self.message_received.all_text
            )
            return

        # If we encounter this flag, it means that the output schema was
        # converted to an item object.
        # See `conatus.actions.json_schema.generate_openai_json_schema`.
        if self.output_schema_was_converted_to_item_object:

            class ItemObject(TypedDict):
                item: self.prompt.output_schema  # type: ignore[name-defined] # pyright: ignore[reportUnknownMemberType, reportInvalidTypeForm]

            type_adapter = TypeAdapter(ItemObject)

        else:
            type_adapter = TypeAdapter(self.prompt.output_schema)

        # The structured output can come either from the text of the message
        # received or from the tool calls.
        candidate_outputs = [
            self.message_received.all_text,
            *(
                tool_call.arguments_as_str
                for tool_call in self.tool_calls
                if (
                    isinstance(tool_call, AIToolCall)
                    and tool_call.could_be_structured_output
                )
            ),
        ]

        validation_was_successful = False
        structured_output: ItemObject | OutputSchemaType | None = None
        for candidate_output in candidate_outputs:
            try:
                output_as_dict = try_parse_json_arguments(
                    candidate_output,
                    suppress_warnings=True,
                    suppress_errors=True,
                )
                structured_output = type_adapter.validate_python(output_as_dict)
                validation_was_successful = True
                break
            except (ValidationError, json.JSONDecodeError, SyntaxError):
                continue

        if not validation_was_successful:
            self.structured_output = None
            return

        if structured_output is None:
            msg = "The structured output was None after validation."
            raise ValueError(msg)

        if self.output_schema_was_converted_to_item_object:
            structured_output = cast("ItemObject", structured_output)
            self.structured_output = structured_output["item"]
        else:
            self.structured_output = cast("OutputSchemaType", structured_output)

    @property
    def messages_sent(self) -> list[AIMessage]:
        """The messages sent to the AI.

        This is the same as the [`AIPrompt.messages`
        ][conatus.models.inputs_outputs.prompt.AIPrompt] field in the
        [`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt] that was
        used to create the response. This is purely a convenience property.
        """
        return list(self.prompt.messages)

    def _tool_calls(
        self,
        *,
        only_local_execution: bool = False,
    ) -> list[AIToolCall | ComputerUseAction]:
        """Get all the tool calls from the assistant message.

        Args:
            only_local_execution: Whether to only include tool calls that
                require local execution.

        Returns:
            The tool calls.
        """
        tool_call_content_parts = (
            self.message_received.tool_call_content_parts
            if not only_local_execution
            else self.message_received.tool_call_content_parts_local_execution
        )
        return [
            tool_call_content_part.tool_call
            for tool_call_content_part in tool_call_content_parts
        ]

    @property
    def tool_calls(self) -> list[AIToolCall | ComputerUseAction]:
        """Get all the tool calls from the assistant message.

        This is different from the `tool_call_content_parts` property,
        which is implemented in some of our subclasses, and which returns all
        the tool calls in our internal representation. This instead returns
        each tool call under the format `(tool_name, {arg_name: arg_value})`.

        Returns:
            The tool calls.
        """
        return self._tool_calls()

    @property
    def tool_call_content_parts_local_execution(
        self,
    ) -> list[AIToolCall | ComputerUseAction]:
        """Get all the tool calls requiring local execution.

        This is different from the `tool_call_content_parts` property, which
        returns all the tool calls in our internal representation. This instead
        returns each tool call under the format
        `(tool_name, {arg_name: arg_value})`.

        Returns:
            The tool calls.
        """
        return self._tool_calls(only_local_execution=True)

    @property
    def code_snippets(self) -> list[str]:
        """Get all the code snippets from the assistant message.

        We filter out the code snippets that are not Python (we do assume
        that if the language is not specified, it is Python).

        Returns:
            The code snippets.
        """
        code_snippets = extract_code_blocks(
            markdown_text=self.message_received.all_text or ""
        )
        return [
            code
            for language, code in code_snippets
            if language in {"python", "py", "python3", "py3", ""}
        ]

    @property
    def conversation_history(self) -> list[ConversationAIMessage]:
        """The conversation history, including prompt and message received."""
        return [*self.prompt.messages, self.message_received]

    def new_conversation_history(
        self,
        *,
        add_tool_response_if_tool_call: bool = False,
    ) -> Iterable[AIMessage]:
        """Generate a new conversation history.

        Convenience method that adds the [`message_received`
        ][conatus.models.inputs_outputs.response.AIResponse.message_received]
        to the [`messages_sent`
        ][conatus.models.inputs_outputs.response.AIResponse.messages_sent]
        field.

        If you want to add a [`ToolResponseAIMessage`
        ][conatus.models.inputs_outputs.messages.ToolResponseAIMessage] after
        the [`message_received`
        ][conatus.models.inputs_outputs.response.AIResponse.message_received]
        if the AI called a tool, you can set the
        `add_tool_response_if_tool_call` argument to `True`.

        Args:
            add_tool_response_if_tool_call (bool): If set to `True`, and
                if the AI called a tool in the last message, we will add an
                [`ToolResponseAIMessage`
                ][conatus.models.inputs_outputs.messages.ToolResponseAIMessage]
                with
                content `{"success": true}` at the end of the new conversation
                history.

        Returns:
            The new conversation history.
        """
        tool_response_messages: list[ToolResponseAIMessage] = []
        if add_tool_response_if_tool_call:
            tool_response_messages.extend(
                ToolResponseAIMessage(
                    content={"success": True},
                    tool_name=part.tool_call.name,
                    tool_call_id=part.tool_call.call_id,
                    success=True,
                )
                for part in self.message_received.content
                if isinstance(part, AssistantAIMessageContentToolCallPart)
            )
        return [
            *self.messages_sent,
            self.message_received,
            *tool_response_messages,
        ]

    @property
    def all_text(self) -> str | None:
        """Get all the text from the assistant message.

        Note that this does not include the reasoning.

        Returns:
            The text from the assistant message.
        """
        return self.message_received.all_text

    @property
    def all_text_including_reasoning(self) -> str | None:
        """Get all the text from the assistant message, including the reasoning.

        Returns:
            The text from the assistant message.
        """
        return self.message_received.all_text_including_reasoning

    @property
    def cost(self) -> float:
        """Get the cost of the AI response.

        Note that if we cannot retrieve the total cost (for whatever reason),
        we return `-1`.
        """
        return self.usage.cost if self.usage else -1

    @property
    def result(self) -> OutputSchemaType | str:
        """Get the result of the AI response.

        Unlike the [`structured_output`
        ][conatus.models.inputs_outputs.response.AIResponse.structured_output]
        attribute, this property will never return `None`. If the structured
        output is not available, we return the text of the message received.

        Returns:
            The result of the AI response.
        """
        return self.structured_output or self.message_received.all_text

    def to_markdown(
        self,
        *,
        include_prompt: bool = True,
    ) -> str:
        """Get the text of the AI response.

        Args:
            include_prompt: Whether to include the prompt in the output.

        Returns:
            The text of the AI response.
        """
        prompt_text = (
            self.prompt.to_markdown() + "\n\n" + "# Message received\n\n"
        )
        response_text = self.message_received.to_markdown()
        return prompt_text + response_text if include_prompt else response_text

    @override
    def __hash__(self) -> int:
        return hash(
            (
                self.prompt,
                self.message_received,
                self.finish_reason,
                self.usage,
                self.uid,
            )
        )


@dataclass
class MockAIResponse(AIResponse):
    """A mock AI response."""

    def __init__(
        self,
        text: str | None = None,
        tool_calls: list[tuple[str, dict[str, JSONType]]] | None = None,
    ) -> None:
        """Initialize the mock AI response.

        Args:
            text: The text of the AI response.
            tool_calls: The tool calls of the AI response.
        """
        content: list[AssistantAIMessageContentPart] = []
        if text is not None:
            content.append(AssistantAIMessageContentTextPart(text=text))
        if tool_calls is not None:
            content.extend(
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        name=tool_call[0],
                        returned_arguments=tool_call[1],
                        call_id="0",
                        type="function",
                    ),
                )
                for tool_call in tool_calls
            )
        super().__init__(
            prompt=AIPrompt(
                messages=[],
                tools=None,
            ),
            message_received=AssistantAIMessage(
                content=content,
                refusal=None,
            ),
        )


@dataclass
class IncompleteAIResponse(Incomplete[AIResponse[OutputSchemaType]]):
    """An incomplete AI response.

    This is a convenience class that allows you to build an AI response
    incrementally.

    For its complete counterpart, see [`AIResponse`
    ][conatus.models.inputs_outputs.response.AIResponse].

    Attributes:
        prompt: The prompt that was used to create the response.
        message_received: The message received from the AI.
        finish_reason: The reason the model stopped generating tokens.
        usage: The usage statistics of the AI response.
        uid: The unique identifier of the AI response.
    """

    prompt: AIPrompt[OutputSchemaType] = field(
        default_factory=AIPrompt[OutputSchemaType]
    )
    message_received: IncompleteAssistantAIMessage = field(
        default_factory=IncompleteAssistantAIMessage,
    )
    finish_reason: FinishReasons | None = None
    usage: CompletionUsage | None = None
    uid: str | None = None

    @property
    def messages_sent(self) -> list[AIMessage]:
        """The messages sent to the AI.

        This is the same as the [`AIPrompt.messages`
        ][conatus.models.inputs_outputs.prompt.AIPrompt] field in the
        [`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt] that was
        used to create the response. This is purely a convenience property.
        """
        return list(self.prompt.messages)

    @override
    def __add__(self, other: Self | None) -> Self:
        """Add an incomplete AI response to another incomplete AI response.

        Args:
            other: The other incomplete AI response.

        Returns:
            The sum of the two incomplete AI responses.
        """
        if other is None:
            return self
        return type(self)(
            prompt=self.prompt,
            message_received=self.message_received + other.message_received,
            finish_reason=self.finish_reason or other.finish_reason,
            usage=(
                self.usage
                if other.usage is None
                else other.usage
                if self.usage is None
                else self.usage + other.usage
            ),
            uid=self.uid or other.uid,
        )

    @override
    def complete(
        self,
        *,
        output_schema_was_converted_to_item_object: bool = False,
    ) -> AIResponse[OutputSchemaType]:
        """Complete the incomplete AI response.

        Args:
            output_schema_was_converted_to_item_object: Whether the output
                schema was converted to an item object.

        Returns:
            The complete AI response.
        """
        return AIResponse[OutputSchemaType](
            prompt=self.prompt,
            message_received=self.message_received.complete(),
            finish_reason=self.finish_reason,
            usage=self.usage,
            uid=self.uid,
            output_schema_was_converted_to_item_object=output_schema_was_converted_to_item_object,
        )
