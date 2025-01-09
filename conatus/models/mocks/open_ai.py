"""Mocks for `OpenAIModel`."""

import asyncio
import time
from collections.abc import AsyncIterator

from openai.types import CompletionUsage as OpenAICompletionUsage
from openai.types.chat import (
    ChatCompletion,
    ChatCompletionMessage,
    ChatCompletionMessageToolCall,
)
from openai.types.chat.chat_completion import Choice
from openai.types.chat.chat_completion_chunk import (
    ChatCompletionChunk,
    ChoiceDelta,
    ChoiceDeltaToolCall,
    ChoiceDeltaToolCallFunction,
)
from openai.types.chat.chat_completion_chunk import Choice as ChoiceChunk
from openai.types.chat.chat_completion_message_tool_call import (
    Function as FunctionDuringModelResponse,
)
from openai.types.completion_usage import (
    CompletionTokensDetails,
    PromptTokensDetails,
)


class MockChatCompletion(ChatCompletion):  # type: ignore[no-any-decorated, no-any-explicit]
    """Mock OpenAI chat completion."""

    choices: list[Choice]

    def __init__(self, content: str) -> None:
        """Initialize the mock chat completion.

        Args:
            content: The content of the mock chat completion.
        """
        unix_timestamp = int(time.time())
        choices = [
            Choice(
                finish_reason="stop",
                index=0,
                message=ChatCompletionMessage(
                    content=content,
                    role="assistant",
                    tool_calls=[
                        ChatCompletionMessageToolCall(
                            id="mock_tool_call_id",
                            function=FunctionDuringModelResponse(
                                name="mock_function_name",
                                arguments="mock_arguments",
                            ),
                            type="function",
                        )
                    ],
                ),
            )
        ]
        super().__init__(
            choices=choices,
            id="mock_id",
            model="mock_model",
            object="chat.completion",
            created=unix_timestamp,
            usage=OpenAICompletionUsage(
                prompt_tokens=101, completion_tokens=102, total_tokens=203
            ),
        )


# This is a highly simplified mock of the OpenAI response stream.
# In practice, it's much longer.
mock_message_stream_chunks = [
    ChatCompletionChunk(
        id="chatcmpl-AnUzv4eD7DR6eDgXjlJ900N9wy7K9",
        choices=[
            ChoiceChunk(
                delta=ChoiceDelta(
                    content="Sure thing! \n Will first ",
                    function_call=None,
                    refusal=None,
                    role="assistant",
                    tool_calls=None,
                ),
                finish_reason=None,
                index=0,
                logprobs=None,
            )
        ],
        created=1736360591,
        model="gpt-4o-2024-08-06",
        object="chat.completion.chunk",
        service_tier=None,
        system_fingerprint="fp_d28bcae782",
        usage=None,
    ),
    ChatCompletionChunk(
        id="chatcmpl-AnUzv4eD7DR6eDgXjlJ900N9wy7K9",
        choices=[
            ChoiceChunk(
                delta=ChoiceDelta(
                    content=(
                        "write a super long message that's just long enough"
                        " for testing purposes"
                    ),
                    function_call=None,
                    refusal=None,
                    role="assistant",
                    tool_calls=None,
                ),
                finish_reason=None,
                index=0,
                logprobs=None,
            )
        ],
        created=1736360591,
        model="gpt-4o-2024-08-06",
        object="chat.completion.chunk",
        service_tier=None,
        system_fingerprint="fp_d28bcae782",
        usage=None,
    ),
    ChatCompletionChunk(
        id="chatcmpl-AnUzv4eD7DR6eDgXjlJ900N9wy7K9",
        choices=[
            ChoiceChunk(
                delta=ChoiceDelta(
                    content=" and then call a tool",
                    function_call=None,
                    refusal=None,
                    role=None,
                    tool_calls=None,
                ),
                finish_reason=None,
                index=0,
                logprobs=None,
            )
        ],
        created=1736360591,
        model="gpt-4o-2024-08-06",
        object="chat.completion.chunk",
        service_tier=None,
        system_fingerprint="fp_d28bcae782",
        usage=None,
    ),
    ChatCompletionChunk(
        id="chatcmpl-AnUzv4eD7DR6eDgXjlJ900N9wy7K9",
        choices=[
            ChoiceChunk(
                delta=ChoiceDelta(
                    content=".",
                    function_call=None,
                    refusal=None,
                    role=None,
                    tool_calls=None,
                ),
                finish_reason=None,
                index=0,
                logprobs=None,
            )
        ],
        created=1736360591,
        model="gpt-4o-2024-08-06",
        object="chat.completion.chunk",
        service_tier=None,
        system_fingerprint="fp_d28bcae782",
        usage=None,
    ),
    ChatCompletionChunk(
        id="chatcmpl-AnUzv4eD7DR6eDgXjlJ900N9wy7K9",
        choices=[
            ChoiceChunk(
                delta=ChoiceDelta(
                    content=None,
                    function_call=None,
                    refusal=None,
                    role=None,
                    tool_calls=[
                        ChoiceDeltaToolCall(
                            index=0,
                            id="call_rz7VkEwkTXiaVBF0dF9pGdK8",
                            function=ChoiceDeltaToolCallFunction(
                                arguments="", name="sum_of_two_numbers"
                            ),
                            type="function",
                        )
                    ],
                ),
                finish_reason=None,
                index=0,
                logprobs=None,
            )
        ],
        created=1736360591,
        model="gpt-4o-2024-08-06",
        object="chat.completion.chunk",
        service_tier=None,
        system_fingerprint="fp_d28bcae782",
        usage=None,
    ),
    ChatCompletionChunk(
        id="chatcmpl-AnUzv4eD7DR6eDgXjlJ900N9wy7K9",
        choices=[
            ChoiceChunk(
                delta=ChoiceDelta(
                    content=None,
                    function_call=None,
                    refusal=None,
                    role=None,
                    tool_calls=[
                        ChoiceDeltaToolCall(
                            index=0,
                            id=None,
                            function=ChoiceDeltaToolCallFunction(
                                arguments='{"a":2222', name=None
                            ),
                            type=None,
                        )
                    ],
                ),
                finish_reason=None,
                index=0,
                logprobs=None,
            )
        ],
        created=1736360591,
        model="gpt-4o-2024-08-06",
        object="chat.completion.chunk",
        service_tier=None,
        system_fingerprint="fp_d28bcae782",
        usage=None,
    ),
    ChatCompletionChunk(
        id="chatcmpl-AnUzv4eD7DR6eDgXjlJ900N9wy7K9",
        choices=[
            ChoiceChunk(
                delta=ChoiceDelta(
                    content=None,
                    function_call=None,
                    refusal=None,
                    role=None,
                    tool_calls=[
                        ChoiceDeltaToolCall(
                            index=0,
                            id=None,
                            function=ChoiceDeltaToolCallFunction(
                                arguments=',"b":3828', name=None
                            ),
                            type=None,
                        )
                    ],
                ),
                finish_reason=None,
                index=0,
                logprobs=None,
            )
        ],
        created=1736360591,
        model="gpt-4o-2024-08-06",
        object="chat.completion.chunk",
        service_tier=None,
        system_fingerprint="fp_d28bcae782",
        usage=None,
    ),
    ChatCompletionChunk(
        id="chatcmpl-AnUzv4eD7DR6eDgXjlJ900N9wy7K9",
        choices=[
            ChoiceChunk(
                delta=ChoiceDelta(
                    content=None,
                    function_call=None,
                    refusal=None,
                    role=None,
                    tool_calls=[
                        ChoiceDeltaToolCall(
                            index=0,
                            id=None,
                            function=ChoiceDeltaToolCallFunction(
                                arguments="}", name=None
                            ),
                            type=None,
                        )
                    ],
                ),
                finish_reason=None,
                index=0,
                logprobs=None,
            )
        ],
        created=1736360591,
        model="gpt-4o-2024-08-06",
        object="chat.completion.chunk",
        service_tier=None,
        system_fingerprint="fp_d28bcae782",
        usage=None,
    ),
    ChatCompletionChunk(
        id="chatcmpl-AnUzv4eD7DR6eDgXjlJ900N9wy7K9",
        choices=[
            ChoiceChunk(
                delta=ChoiceDelta(
                    content=None,
                    function_call=None,
                    refusal=None,
                    role=None,
                    tool_calls=None,
                ),
                finish_reason="tool_calls",
                index=0,
                logprobs=None,
            )
        ],
        created=1736360591,
        model="gpt-4o-2024-08-06",
        object="chat.completion.chunk",
        service_tier=None,
        system_fingerprint="fp_d28bcae782",
        usage=OpenAICompletionUsage(
            completion_tokens=22,
            prompt_tokens=351,
            total_tokens=373,
            completion_tokens_details=CompletionTokensDetails(
                accepted_prediction_tokens=0,
                audio_tokens=0,
                reasoning_tokens=0,
                rejected_prediction_tokens=0,
            ),
            prompt_tokens_details=PromptTokensDetails(
                audio_tokens=0, cached_tokens=0
            ),
        ),
    ),
]


async def create_mock_stream(
    chunks: list[ChatCompletionChunk], delay: float = 0.1
) -> AsyncIterator[ChatCompletionChunk]:
    """Create a mock stream of chunks.

    Args:
        chunks: List of chunks to stream (typically ChatCompletionChunk objects)
        delay: Delay between chunks in seconds (default: 0.1)

    Yields:
        AsyncIterator yielding the chunks with specified delay
    """
    for chunk in chunks:
        await asyncio.sleep(delay)
        yield chunk


async def mock_stream(delay: float = 0.1) -> AsyncIterator[ChatCompletionChunk]:
    """Fake stream of OpenAI chunks.

    Returns:
        AsyncIterator yielding the chunks with specified delay
    """
    return create_mock_stream(mock_message_stream_chunks, delay)
