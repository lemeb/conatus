"""Mocks for [`OpenAIModel`][conatus.models.open_ai.OpenAIModel]."""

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
from openai.types.responses import (
    ResponseOutputItemAddedEvent,
    ResponseReasoningSummaryPartAddedEvent,
)
from openai.types.responses.function_tool import FunctionTool
from openai.types.responses.response import Response
from openai.types.responses.response_completed_event import (
    ResponseCompletedEvent,
)
from openai.types.responses.response_content_part_added_event import (
    ResponseContentPartAddedEvent,
)
from openai.types.responses.response_content_part_done_event import (
    ResponseContentPartDoneEvent,
)
from openai.types.responses.response_created_event import (
    ResponseCreatedEvent,
)
from openai.types.responses.response_function_call_arguments_delta_event import (  # noqa: E501
    ResponseFunctionCallArgumentsDeltaEvent,
)
from openai.types.responses.response_function_call_arguments_done_event import (
    ResponseFunctionCallArgumentsDoneEvent,
)
from openai.types.responses.response_function_tool_call import (
    ResponseFunctionToolCall,
)
from openai.types.responses.response_in_progress_event import (
    ResponseInProgressEvent,
)
from openai.types.responses.response_output_item_done_event import (
    ResponseOutputItemDoneEvent,
)
from openai.types.responses.response_output_message import ResponseOutputMessage
from openai.types.responses.response_output_text import (
    ResponseOutputText,
)
from openai.types.responses.response_reasoning_item import (
    ResponseReasoningItem,
)
from openai.types.responses.response_reasoning_summary_part_added_event import (
    Part as PartAdded,
)
from openai.types.responses.response_reasoning_summary_part_done_event import (
    Part as PartDone,
)
from openai.types.responses.response_reasoning_summary_part_done_event import (
    ResponseReasoningSummaryPartDoneEvent,
)
from openai.types.responses.response_reasoning_summary_text_delta_event import (
    ResponseReasoningSummaryTextDeltaEvent,
)
from openai.types.responses.response_reasoning_summary_text_done_event import (
    ResponseReasoningSummaryTextDoneEvent,
)
from openai.types.responses.response_stream_event import ResponseStreamEvent
from openai.types.responses.response_text_config import ResponseTextConfig
from openai.types.responses.response_text_delta_event import (
    ResponseTextDeltaEvent,
)
from openai.types.responses.response_text_done_event import (
    ResponseTextDoneEvent,
)
from openai.types.responses.response_usage import (
    InputTokensDetails,
    OutputTokensDetails,
    ResponseUsage,
)
from openai.types.shared.reasoning import Reasoning
from openai.types.shared.response_format_text import ResponseFormatText


class MockChatCompletion(ChatCompletion):
    """Mock OpenAI chat completion that can be used to test the OpenAI model.

    The structure of that mock is very simple; it is supposed to be the simplest
    possible message that is retrieved from the OpenAI API.

    At initialization, the user prompt is passed in and the mock is initialized
    with a single assistant message with the user prompt as the content.
    """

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


class MockResponse(Response):
    """Mock OpenAI response that can be used to test the OpenAI model.

    The structure follows the expected structure of payloads sent by OpenAI's
    Responses API.

    At initialization, the user prompt is passed in and the mock is initialized
    with a single assistant message with the user prompt as the content.
    """

    def __init__(self, content: str) -> None:
        """Initialize the mock response."""
        super().__init__(
            id="mock_id",
            created_at=int(time.time()),
            model="mock_model",
            object="response",
            output=[
                ResponseOutputMessage(
                    id="mock_id",
                    content=[
                        ResponseOutputText(
                            annotations=[],
                            text=content,
                            type="output_text",
                        )
                    ],
                    role="assistant",
                    status="completed",
                    type="message",
                )
            ],
            parallel_tool_calls=True,
            tool_choice="auto",
            tools=[],
            usage=ResponseUsage(
                input_tokens=101,
                output_tokens=102,
                total_tokens=203,
                output_tokens_details=OutputTokensDetails(
                    reasoning_tokens=101,
                ),
                input_tokens_details=InputTokensDetails(
                    cached_tokens=101,
                ),
            ),
        )


def create_mock_chat_completion_chunk_cc() -> list[ChatCompletionChunk]:
    """Create a mock chat completion chunk.

    Returns:
        List of mock chat completion chunks.
    """
    # This is a highly simplified mock of the OpenAI response stream.
    # In practice, it's much longer.
    return [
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


def create_mock_response_stream_events() -> list[ResponseStreamEvent]:
    """Create a list of mock response stream events.

    Returns:
        List of mock response stream events.
    """
    first_tool_call_uid = "fc_67d23xx00001sxx_xx_4d"
    first_tool_call_call_id = "call_Fcs_Erx-i"
    first_tool_call_name = "get_weather"
    first_tool_call_arguments = (
        '{"location":"<<var:location>>","unit":"c","return":"weather_msg"}'
    )
    second_tool_call_uid = "fc_67d-23x-xx8-493-02as_xx_xx+_d"
    second_tool_call_call_id = "call_Fx_x-xc-1293=sss_ss-sxi"
    second_tool_call_name = "translate_to_language"
    second_tool_call_arguments = (
        '{"text":"<<var:weather_msg>>",'
        '"from_language":"en",'
        '"to_language":"es",'
        '"return":"translated_msg"}'
    )
    third_tool_call_uid = "fc_67d23b=b92840-1bbs=ssx-x=x=x=4d"
    third_tool_call_call_id = "call_F=c=sf0-we=r=xi"
    third_tool_call_name = "terminate"
    third_tool_call_arguments = (
        '{"success": True, "result": "<<var:translated_msg>>"}'
    )
    return [
        ResponseCreatedEvent(
            sequence_number=0,
            response=Response(
                id="resp_67d233de28748190a5bd09e5",
                created_at=1741829086.0,
                error=None,
                incomplete_details=None,
                instructions=None,
                metadata={},
                model="o1-2024-12-17",
                object="response",
                output=[],
                parallel_tool_calls=True,
                temperature=1.0,
                tool_choice="auto",
                tools=[
                    FunctionTool(
                        name="get_weather",
                        parameters={
                            "type": "object",
                            "properties": {
                                "location": {
                                    "type": "string",
                                    "description": (
                                        "The city and state e.g."
                                        " San Francisco, CA"
                                    ),
                                },
                                "unit": {"type": "string", "enum": ["c", "f"]},
                            },
                            "additionalProperties": False,
                            "required": ["location", "unit"],
                        },
                        strict=True,
                        type="function",
                        description="Determine weather in my location",
                    )
                ],
                top_p=1.0,
                max_output_tokens=10000,
                previous_response_id=None,
                reasoning=Reasoning(effort="medium", generate_summary=None),
                status="in_progress",
                text=ResponseTextConfig(format=ResponseFormatText(type="text")),
                truncation="disabled",
                usage=None,
                user=None,
            ),
            type="response.created",
        ),
        ResponseInProgressEvent(
            sequence_number=1,
            response=Response(
                id="resp_67d233de28748190a5bd09e5",
                created_at=1741829086.0,
                error=None,
                incomplete_details=None,
                instructions=None,
                metadata={},
                model="o1-2024-12-17",
                object="response",
                output=[],
                parallel_tool_calls=True,
                temperature=1.0,
                tool_choice="auto",
                tools=[
                    FunctionTool(
                        name="get_weather",
                        parameters={
                            "type": "object",
                            "properties": {
                                "location": {
                                    "type": "string",
                                    "description": (
                                        "The city and state"
                                        " e.g. San Francisco, CA"
                                    ),
                                },
                                "unit": {"type": "string", "enum": ["c", "f"]},
                            },
                            "additionalProperties": False,
                            "required": ["location", "unit"],
                        },
                        strict=True,
                        type="function",
                        description="Determine weather in my location",
                    )
                ],
                top_p=1.0,
                max_output_tokens=10000,
                previous_response_id=None,
                reasoning=Reasoning(effort="medium", generate_summary=None),
                status="in_progress",
                text=ResponseTextConfig(format=ResponseFormatText(type="text")),
                truncation="disabled",
                usage=None,
                user=None,
            ),
            type="response.in_progress",
        ),
        ResponseOutputItemAddedEvent(
            sequence_number=2,
            item=ResponseReasoningItem(
                id="rs_67d233e09e588190985186bfcdd1",
                summary=[],
                type="reasoning",
                status=None,
            ),
            output_index=0,
            type="response.output_item.added",
        ),
        ResponseReasoningSummaryPartAddedEvent(
            sequence_number=3,
            item_id="rs_67d233e09e588190985186bfcdd1",
            output_index=0,
            part=PartAdded(text="", type="summary_text"),
            summary_index=0,
            type="response.reasoning_summary_part.added",
        ),
        ResponseReasoningSummaryTextDeltaEvent(
            sequence_number=4,
            delta="**Explain",
            item_id="rs_67d233e09e588190985186bfcdd1",
            output_index=0,
            summary_index=0,
            type="response.reasoning_summary_text.delta",
        ),
        ResponseReasoningSummaryTextDeltaEvent(
            sequence_number=5,
            delta="ing ",
            item_id="rs_67d233e09e588190985186bfcdd1",
            output_index=0,
            summary_index=0,
            type="response.reasoning_summary_text.delta",
        ),
        ResponseReasoningSummaryTextDoneEvent(
            sequence_number=6,
            item_id="rs_67d233e09e588190985186bfcdd1",
            output_index=0,
            summary_index=0,
            text="**Explaining ",
            type="response.reasoning_summary_text.done",
        ),
        ResponseReasoningSummaryPartDoneEvent(
            sequence_number=7,
            item_id="rs_67d233e09e588190985186bfcdd1",
            output_index=0,
            part=PartDone(
                text="**Explaining ",
                type="summary_text",
            ),
            summary_index=0,
            type="response.reasoning_summary_part.done",
        ),
        ResponseOutputItemDoneEvent(
            sequence_number=8,
            item=ResponseReasoningItem(
                id="rs_67d233e09e588190985186bfcdd1",
                summary=[],
                type="reasoning",
                status=None,
            ),
            output_index=0,
            type="response.output_item.done",
        ),
        ResponseOutputItemAddedEvent(
            sequence_number=9,
            item=ResponseOutputMessage(
                id="msg_67d24d8abb1c8190bb67d4b",
                content=[],
                role="assistant",
                status="in_progress",
                type="message",
            ),
            output_index=1,
            type="response.output_item.added",
        ),
        ResponseContentPartAddedEvent(
            sequence_number=10,
            content_index=0,
            item_id="msg_67d24d8abb1c8190bb67d4b",
            output_index=1,
            part=ResponseOutputText(
                annotations=[], text="", type="output_text"
            ),
            type="response.content_part.added",
        ),
        ResponseTextDeltaEvent(
            sequence_number=11,
            content_index=0,
            delta="I'll",
            item_id="msg_67d24d8abb1c8190bb67d4b",
            output_index=1,
            type="response.output_text.delta",
        ),
        ResponseTextDeltaEvent(
            sequence_number=12,
            content_index=0,
            delta=" check the current weather for you in Panama.",
            item_id="msg_67d24d8abb1c8190bb67d4b",
            output_index=1,
            type="response.output_text.delta",
        ),
        ResponseTextDoneEvent(
            sequence_number=13,
            content_index=0,
            item_id="msg_67d24d8abb1c8190bb67d4b",
            output_index=1,
            text="I'll check the current weather for you in Panama.",
            type="response.output_text.done",
        ),
        ResponseContentPartDoneEvent(
            sequence_number=14,
            content_index=0,
            item_id="msg_67d24d8abb1c8190bb67d4b",
            output_index=1,
            part=ResponseOutputText(
                annotations=[],
                text="I'll check the current weather for you in Panama.",
                type="output_text",
            ),
            type="response.content_part.done",
        ),
        ResponseOutputItemDoneEvent(
            sequence_number=15,
            item=ResponseOutputMessage(
                id="msg_67d24d8abb1c8190bb67d4b",
                content=[
                    ResponseOutputText(
                        annotations=[],
                        text=(
                            "I'll check the current weather for you in Panama."
                        ),
                        type="output_text",
                    )
                ],
                role="assistant",
                status="completed",
                type="message",
            ),
            output_index=1,
            type="response.output_item.done",
        ),
        ResponseOutputItemAddedEvent(
            sequence_number=16,
            item=ResponseFunctionToolCall(
                id=first_tool_call_uid,
                arguments=first_tool_call_arguments,
                call_id=first_tool_call_call_id,
                name=first_tool_call_name,
                type="function_call",
                status="in_progress",
            ),
            output_index=2,
            type="response.output_item.added",
        ),
        ResponseFunctionCallArgumentsDeltaEvent(
            sequence_number=17,
            delta=first_tool_call_arguments[:20],
            item_id=first_tool_call_uid,
            output_index=2,
            type="response.function_call_arguments.delta",
        ),
        ResponseFunctionCallArgumentsDeltaEvent(
            sequence_number=18,
            delta=first_tool_call_arguments[20:],
            item_id=first_tool_call_uid,
            output_index=2,
            type="response.function_call_arguments.delta",
        ),
        ResponseFunctionCallArgumentsDoneEvent(
            sequence_number=19,
            arguments=first_tool_call_arguments,
            item_id=first_tool_call_uid,
            output_index=2,
            type="response.function_call_arguments.done",
        ),
        ResponseOutputItemDoneEvent(
            sequence_number=20,
            item=ResponseFunctionToolCall(
                id=first_tool_call_uid,
                arguments=first_tool_call_arguments,
                call_id=first_tool_call_call_id,
                name=first_tool_call_name,
                type="function_call",
                status="completed",
            ),
            output_index=2,
            type="response.output_item.done",
        ),
        ResponseOutputItemAddedEvent(
            sequence_number=21,
            item=ResponseFunctionToolCall(
                id=second_tool_call_uid,
                arguments=second_tool_call_arguments,
                call_id=second_tool_call_call_id,
                name=second_tool_call_name,
                type="function_call",
                status="in_progress",
            ),
            output_index=3,
            type="response.output_item.added",
        ),
        ResponseFunctionCallArgumentsDeltaEvent(
            sequence_number=22,
            delta=second_tool_call_arguments[:20],
            item_id=second_tool_call_uid,
            output_index=3,
            type="response.function_call_arguments.delta",
        ),
        ResponseFunctionCallArgumentsDeltaEvent(
            sequence_number=23,
            delta=second_tool_call_arguments[20:],
            item_id=second_tool_call_uid,
            output_index=3,
            type="response.function_call_arguments.delta",
        ),
        ResponseFunctionCallArgumentsDoneEvent(
            sequence_number=24,
            arguments=second_tool_call_arguments,
            item_id=second_tool_call_uid,
            output_index=3,
            type="response.function_call_arguments.done",
        ),
        ResponseOutputItemDoneEvent(
            sequence_number=25,
            item=ResponseFunctionToolCall(
                id=second_tool_call_uid,
                arguments=second_tool_call_arguments,
                call_id=second_tool_call_call_id,
                name=second_tool_call_name,
                type="function_call",
                status="completed",
            ),
            output_index=3,
            type="response.output_item.done",
        ),
        ResponseOutputItemAddedEvent(
            sequence_number=26,
            item=ResponseFunctionToolCall(
                id=third_tool_call_uid,
                arguments=third_tool_call_arguments,
                call_id=third_tool_call_call_id,
                name=third_tool_call_name,
                type="function_call",
                status="in_progress",
            ),
            output_index=4,
            type="response.output_item.added",
        ),
        ResponseFunctionCallArgumentsDeltaEvent(
            sequence_number=27,
            delta=third_tool_call_arguments[:20],
            item_id=third_tool_call_uid,
            output_index=4,
            type="response.function_call_arguments.delta",
        ),
        ResponseFunctionCallArgumentsDeltaEvent(
            sequence_number=28,
            delta=third_tool_call_arguments[20:],
            item_id=third_tool_call_uid,
            output_index=4,
            type="response.function_call_arguments.delta",
        ),
        ResponseFunctionCallArgumentsDoneEvent(
            sequence_number=29,
            arguments=third_tool_call_arguments,
            item_id=third_tool_call_uid,
            output_index=4,
            type="response.function_call_arguments.done",
        ),
        ResponseOutputItemDoneEvent(
            sequence_number=30,
            item=ResponseFunctionToolCall(
                id=third_tool_call_uid,
                arguments=third_tool_call_arguments,
                call_id=third_tool_call_call_id,
                name=third_tool_call_name,
                type="function_call",
                status="completed",
            ),
            output_index=4,
            type="response.output_item.done",
        ),
        ResponseCompletedEvent(
            sequence_number=31,
            response=Response(
                id="resp_67d233de28748190a5bd09e5",
                created_at=1741829000.0,
                error=None,
                incomplete_details=None,
                instructions=None,
                metadata={},
                model="o1-2024-12-17",
                object="response",
                output=[
                    ResponseReasoningItem(
                        id="rs_67d233e09e588190985186bfcdd1",
                        summary=[],
                        type="reasoning",
                        status=None,
                    ),
                    ResponseOutputMessage(
                        id="msg_67d24d8abb1c8190bb67d4b",
                        content=[
                            ResponseOutputText(
                                annotations=[],
                                text=(
                                    "I'll check the current weather for you in "
                                    "Panama."
                                ),
                                type="output_text",
                            )
                        ],
                        role="assistant",
                        status="completed",
                        type="message",
                    ),
                    ResponseFunctionToolCall(
                        id=first_tool_call_uid,
                        arguments=first_tool_call_arguments,
                        call_id=first_tool_call_call_id,
                        name=first_tool_call_name,
                        type="function_call",
                        status="completed",
                    ),
                    ResponseFunctionToolCall(
                        id=second_tool_call_uid,
                        arguments=second_tool_call_arguments,
                        call_id=second_tool_call_call_id,
                        name=second_tool_call_name,
                        type="function_call",
                    ),
                    ResponseFunctionToolCall(
                        id=third_tool_call_uid,
                        arguments=third_tool_call_arguments,
                        call_id=third_tool_call_call_id,
                        name=third_tool_call_name,
                        type="function_call",
                    ),
                ],
                parallel_tool_calls=True,
                temperature=1.0,
                tool_choice="auto",
                tools=[
                    FunctionTool(
                        name="get_weather",
                        parameters={
                            "type": "object",
                            "properties": {
                                "location": {
                                    "type": "string",
                                    "description": (
                                        "The city and state e.g. "
                                        "San Francisco, CA"
                                    ),
                                },
                                "unit": {"type": "string", "enum": ["c", "f"]},
                            },
                            "additionalProperties": False,
                            "required": ["location", "unit"],
                        },
                        strict=True,
                        type="function",
                        description="Determine weather in my location",
                    )
                ],
                top_p=1.0,
                max_output_tokens=10000,
                previous_response_id=None,
                reasoning=Reasoning(effort="medium", generate_summary=None),
                status="completed",
                text=ResponseTextConfig(format=ResponseFormatText(type="text")),
                truncation="disabled",
                usage=ResponseUsage(
                    input_tokens=140,
                    output_tokens=215,
                    output_tokens_details=OutputTokensDetails(
                        reasoning_tokens=192
                    ),
                    total_tokens=355,
                    input_tokens_details=InputTokensDetails(
                        cached_tokens=101,
                    ),
                ),
                user=None,
            ),
            type="response.completed",
        ),
    ]


async def create_mock_stream_cc(
    chunks: list[ChatCompletionChunk], delay: float = 0.1
) -> AsyncIterator[ChatCompletionChunk]:
    """Create a mock stream of chat completion chunks.

    Args:
        chunks: List of chunks to stream (typically ChatCompletionChunk objects)
        delay: Delay between chunks in seconds (default: 0.1)

    Yields:
        AsyncIterator yielding the chunks with specified delay
    """
    for chunk in chunks:
        await asyncio.sleep(delay)
        yield chunk


async def create_mock_stream_response(
    chunks: list[ResponseStreamEvent], delay: float = 0.1
) -> AsyncIterator[ResponseStreamEvent]:
    """Create a mock stream of response events.

    Args:
        chunks: List of response events to stream
        delay: Delay between chunks in seconds (default: 0.1)

    Yields:
        AsyncIterator yielding the chunks with specified delay
    """
    for chunk in chunks:
        await asyncio.sleep(delay)
        yield chunk


async def mock_stream_cc(
    delay: float = 0,
    chunks: list[ChatCompletionChunk] | None = None,
) -> AsyncIterator[ChatCompletionChunk]:
    """Fake stream of OpenAI Chat Completion chunks.

    Args:
        delay: Delay between chunks in seconds (default: 0)
        chunks: List of chunks to stream. If not provided, the default mock
            chat completion chunks are used.

    Returns:
        AsyncIterator yielding the chunks with specified delay
    """
    return create_mock_stream_cc(
        chunks or create_mock_chat_completion_chunk_cc(), delay
    )


async def mock_stream_response(
    delay: float = 0,
    chunks: list[ResponseStreamEvent] | None = None,
) -> AsyncIterator[ResponseStreamEvent]:
    """Fake stream of OpenAI response events.

    Args:
        delay: Delay between chunks in seconds (default: 0)
        chunks: List of response events to stream. If not provided, the default
            mock response stream events are used.

    Returns:
        AsyncIterator yielding the chunks with specified delay
    """
    return create_mock_stream_response(
        chunks or create_mock_response_stream_events(), delay
    )


async def mock_cc(
    content: str | None = None, message: ChatCompletion | None = None
) -> ChatCompletion:
    """Mock OpenAI chat completion.

    By default, you get a mock chat completion with a simple message. If you
    want to get a message with a specific content, you can pass a `content`
    argument. You can also pass a `message` argument to get a message with a
    specific structure.

    Args:
        content: The content of the mock chat completion.
        message: The message to return.

    Returns:
        The mock chat completion.
    """
    if message is not None:  # pragma: no branch
        return message  # pragma: no cover
    if content is None:  # pragma: no branch
        content = "Hello, world!"  # pragma: no cover
    return MockChatCompletion(content)


async def mock_response(
    content: str | None = None, message: Response | None = None
) -> Response:
    """Mock OpenAI response.

    By default, you get a mock response with a simple message. If you want to
    get a message with a specific content, you can pass a `content` argument.
    You can also pass a `message` argument to get a message with a specific
    structure.

    Args:
        content: The content of the mock response.
        message: The message to return.

    Returns:
        The mock response.
    """
    if message is not None:  # pragma: no branch
        return message  # pragma: no cover
    if content is None:  # pragma: no branch
        content = "Hello, world!"  # pragma: no cover
    return MockResponse(content)
