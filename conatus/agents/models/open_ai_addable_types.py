"""OpenAI Addable types.

Handling streaming chunks is tough. One particular source of complexity is that
the developer using OpenAI's API is responsible for handling the chunks and
adding them together. In other words, you're in charge of creating the result
of an AI message from the all the information contained in the chunks.

This module defines subclasses of the OpenAI non-streaming types that can be
added together. That way, you can take the chunks from the streaming responses,
convert them into these non-streaming types, and just add them together as you
obtain more chunks. This is made possible because we override the `__add__`
and `__radd__` operators.
"""

from typing import cast

from openai.types.chat.chat_completion import ChatCompletion, Choice
from openai.types.chat.chat_completion_chunk import (
    ChatCompletionChunk,
    ChoiceDelta,
    ChoiceDeltaToolCall,
    ChoiceDeltaToolCallFunction,
)
from openai.types.chat.chat_completion_chunk import Choice as ChunkChoice
from openai.types.chat.chat_completion_message import ChatCompletionMessage
from openai.types.chat.chat_completion_message_tool_call import (
    ChatCompletionMessageToolCall,
    Function,
)
from openai.types.completion_usage import CompletionUsage


class AddableCompletionUsage(CompletionUsage):
    """Data structure to store the usage of a completion.

    Through the `__add__` and `__radd__` operators, this class can be added to
    another instance of `AddableCompletionUsage`, or to a `CompletionUsage`.
    """

    @classmethod
    def from_completion_usage(
        cls, completion_usage: CompletionUsage | None
    ) -> "AddableCompletionUsage":
        """Create an `AddableCompletionUsage` from a `CompletionUsage`.

        Args:
            completion_usage: The instance of `CompletionUsage`.

        Returns:
            (AddableCompletionUsage): The instance of `AddableCompletionUsage`.
        """
        return (
            cls(
                prompt_tokens=completion_usage.prompt_tokens,
                completion_tokens=completion_usage.completion_tokens,
                total_tokens=completion_usage.total_tokens,
            )
            if completion_usage
            else cls(
                prompt_tokens=0,
                completion_tokens=0,
                total_tokens=0,
            )
        )

    def __add__(
        self, other: CompletionUsage | None
    ) -> "AddableCompletionUsage":
        """Add a `AddableCompletionUsage` and a `CompletionUsage`.

        Args:
            other: The instance of `CompletionUsage`.

        Returns:
            (AddableCompletionUsage): The instance of `AddableCompletionUsage`
                that is the sum of the two.
        """
        return (
            AddableCompletionUsage(
                prompt_tokens=self.prompt_tokens + other.prompt_tokens,
                completion_tokens=self.completion_tokens
                + other.completion_tokens,
                total_tokens=self.total_tokens + other.total_tokens,
            )
            if other
            else self
        )

    def __radd__(
        self, other: CompletionUsage | None
    ) -> "AddableCompletionUsage":
        """Add a `AddableCompletionUsage` and a `CompletionUsage`.

        Args:
            other: The instance of `CompletionUsage`.

        Returns:
            (AddableCompletionUsage): The instance of `AddableCompletionUsage`
            that is the sum of the two.
        """
        return self + other


class AddableCompletionFunction(Function):
    """Data structure to store the completion of a tool call for a function.

    Through the `__add__` and `__radd__` operators, this class can be added to
    another instance of `AddableCompletionFunction`, or to a
    `ChoiceDeltaToolCallFunction`.
    """

    @staticmethod
    def from_choice_delta_fn_call(
        choice_delta_fn_call: ChoiceDeltaToolCallFunction | None,
    ) -> "AddableCompletionFunction":
        """Create an `AddableCompletionFunction` from `ChoiceDeltaFunctionCall`.

        Args:
            choice_delta_fn_call: The instance of `ChoiceDeltaFunctionCall`.

        Returns:
            AddableCompletionFunction: The instance of
                `AddableCompletionFunction`.
        """
        arguments = getattr(choice_delta_fn_call, "arguments", None) or ""
        name = getattr(choice_delta_fn_call, "name", None) or ""
        return AddableCompletionFunction(
            arguments=arguments,
            name=name,
        )

    def __add__(
        self, other: ChoiceDeltaToolCallFunction | None
    ) -> "AddableCompletionFunction":
        """Add a `AddableCompletionFunction` and a `ChoiceDeltaFunctionCall`.

        Args:
            other: The instance of `ChoiceDeltaFunctionCall`.

        Returns:
            (AddableCompletionFunction): The instance of
                `AddableCompletionFunction`.
        """
        if not other:
            return self
        arguments = (self.arguments or "") + (other.arguments or "")
        name = (self.name or "") + (other.name or "")
        return AddableCompletionFunction(
            arguments=arguments,
            name=name,
        )

    def __radd__(
        self, other: ChoiceDeltaToolCallFunction | None
    ) -> "AddableCompletionFunction":
        """Add a `AddableCompletionFunction` and a `ChoiceDeltaFunctionCall`.

        Args:
            other: The instance of `ChoiceDeltaFunctionCall`.

        Returns:
            (AddableCompletionFunction): The instance of
                `AddableCompletionFunction`.
        """
        return self + other


class AddableCompletionMessage(ChatCompletionMessage):
    """Data structure to store a message completion.

    Through the `__add__` and `__radd__` operators, this class can be added to
    another instance of `AddableCompletionMessage`, or to a `ChoiceDelta`.
    """

    @staticmethod
    def process_tool_calls(
        tool_calls_so_far: list[ChatCompletionMessageToolCall],
        tool_calls_delta: list[ChoiceDeltaToolCall] | None,
    ) -> list[ChatCompletionMessageToolCall]:
        """Process the tool calls.

        Args:
            tool_calls_so_far: The tool calls so far.
            tool_calls_delta: The tool calls delta.

        Returns:
            (list[ChatCompletionMessageToolCall]): The processed tool calls.
        """
        if not tool_calls_delta:
            return tool_calls_so_far
        tool_calls = tool_calls_so_far.copy()
        max_tool_calls_index = len(tool_calls)
        for tool_call in tool_calls_delta:
            if tool_call.index >= max_tool_calls_index:
                tool_calls.append(
                    ChatCompletionMessageToolCall(
                        id=tool_call.id or "",
                        function=AddableCompletionFunction.from_choice_delta_fn_call(
                            tool_call.function
                        ),
                        type="function",
                    )
                )
            else:
                tool_calls[tool_call.index] = ChatCompletionMessageToolCall(
                    id=tool_call.id or "",
                    function=cast(
                        "AddableCompletionFunction",
                        tool_calls[tool_call.index].function,
                    )
                    + tool_call.function,
                    type="function",
                )
        return tool_calls

    @classmethod
    def from_delta(cls, delta: ChoiceDelta) -> "AddableCompletionMessage":
        """Create an `AddableCompletionMessage` from a `ChoiceDelta`.

        Args:
            delta: The instance of `ChoiceDelta`.

        Returns:
            (AddableCompletionMessage): The instance of
                `AddableCompletionMessage`.
        """
        original_tool_call: list[ChatCompletionMessageToolCall] = []
        return AddableCompletionMessage(
            content=delta.content,
            refusal=delta.refusal,
            role="assistant",
            tool_calls=cls.process_tool_calls(
                original_tool_call, delta.tool_calls
            ),
        )

    def __add__(self, other: ChoiceDelta) -> "AddableCompletionMessage":
        """Add a `AddableCompletionMessage` and a `ChoiceDelta`.

        Args:
            other: The instance of `ChoiceDelta`.

        Returns:
            (AddableCompletionMessage): The instance of
                `AddableCompletionMessage` that is the sum of the two.
        """
        content = (self.content or "") + (getattr(other, "content", "") or "")
        refusal = (self.refusal or "") + (getattr(other, "refusal", "") or "")
        return (
            AddableCompletionMessage(
                content=content,
                refusal=refusal,
                role=self.role,
                tool_calls=self.process_tool_calls(
                    self.tool_calls or [],
                    getattr(other, "tool_calls", None),
                ),
            )
            if other
            else self
        )

    def __radd__(self, other: ChoiceDelta) -> "AddableCompletionMessage":
        """Add a `AddableCompletionMessage` and a `ChoiceDelta`.

        Args:
            other: The instance of `ChoiceDelta`.

        Returns:
            (AddableCompletionMessage): The instance of
                `AddableCompletionMessage` that is the sum of the two.
        """
        return other + self


class AddableCompletionChoice(Choice):
    """Data structure to store a completion choice.

    Through the `__add__` and `__radd__` operators, this class can be added to
    another instance of `AddableCompletionChoice`, or to a `ChunkChoice`.
    """

    @staticmethod
    def from_choice(choice: ChunkChoice) -> "AddableCompletionChoice":
        """Create an `AddableCompletionChoice` from a `ChunkChoice`.

        Args:
            choice: The instance of `ChunkChoice`.

        Returns:
            (AddableCompletionChoice): The instance of
                `AddableCompletionChoice`.
        """
        return AddableCompletionChoice(
            finish_reason=choice.finish_reason or "stop",
            index=choice.index,
            message=AddableCompletionMessage.from_delta(choice.delta),
        )

    def __add__(self, other: ChunkChoice) -> "AddableCompletionChoice":
        """Add a `AddableCompletionChoice` and a `ChunkChoice`.

        Args:
            other: The instance of `ChunkChoice`.

        Returns:
            (AddableCompletionChoice): The instance of `AddableCompletionChoice`
            that is the sum of the two.
        """
        message = cast("AddableCompletionMessage", self.message)
        return (
            AddableCompletionChoice(
                # If the other has a finish reason, we overwrite the current one
                # because most likely the first one was a `stop` placeholder.
                finish_reason=other.finish_reason or self.finish_reason,
                index=self.index,
                message=message + other.delta,
            )
            if other
            else self
        )

    def __radd__(self, other: ChunkChoice) -> "AddableCompletionChoice":
        """Add a `AddableCompletionChoice` and a `ChunkChoice`.

        Args:
            other: The instance of `ChunkChoice`.

        Returns:
            (AddableCompletionChoice): The instance of `AddableCompletionChoice`
            that is the sum of the two.
        """
        return other + self


class AddableCompletion(ChatCompletion):
    """Data structure to store a chat completion.

    Through the `__add__` and `__radd__` operators, this class can be added to
    another instance of `AddableCompletion`, or to a `ChatCompletionChunk`.
    """

    @staticmethod
    def from_completion_chunk(
        completion_chunk: ChatCompletionChunk | None,
    ) -> "AddableCompletion":
        """Create an `AddableCompletion` from a `ChatCompletionChunk`.

        Args:
            completion_chunk: The instance of `ChatCompletionChunk`.

        Returns:
            (AddableCompletion): The instance of `AddableCompletion`.
        """
        return (
            AddableCompletion(
                id=completion_chunk.id,
                created=completion_chunk.created,
                model=completion_chunk.model,
                object="chat.completion",
                choices=[
                    AddableCompletionChoice.from_choice(
                        completion_chunk.choices[0]
                    )
                ],
                usage=AddableCompletionUsage.from_completion_usage(
                    completion_chunk.usage
                ),
            )
            if completion_chunk
            else AddableCompletion(
                id="",
                created=0,
                model="",
                object="chat.completion",
                choices=[],
                usage=AddableCompletionUsage(
                    prompt_tokens=0,
                    completion_tokens=0,
                    total_tokens=0,
                ),
            )
        )

    def __add__(self, other: ChatCompletionChunk) -> "AddableCompletion":
        """Add a `AddableCompletion` and a `ChatCompletionChunk`.

        Args:
            other: The instance of `ChatCompletionChunk`.

        Returns:
            (AddableCompletion): The instance of `AddableCompletion` that is the
                sum of the two.
        """
        choice0 = cast("AddableCompletionChoice", self.choices[0])
        if len(other.choices) > 0:
            choice0 += other.choices[0]
        usage = cast("AddableCompletionUsage", self.usage)
        return (
            AddableCompletion(
                id=other.id or self.id,
                created=other.created or self.created,
                model=other.model or self.model,
                object=self.object,
                choices=[choice0],
                usage=usage + other.usage,
            )
            if other
            else self
        )

    def __radd__(self, other: ChatCompletionChunk) -> "AddableCompletion":
        """Add a `AddableCompletion` and a `ChatCompletionChunk`.

        Args:
            other: The instance of `ChatCompletionChunk`.

        Returns:
            (AddableCompletion): The instance of `AddableCompletion` that is the
                sum of the two.
        """
        return other + self
