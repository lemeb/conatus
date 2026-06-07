# pyright: reportPrivateUsage=false
# Fine to not have docstrings that are perfect
# ruff: noqa: DOC201
import json
import sys
from collections import OrderedDict
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import TYPE_CHECKING, Literal, cast

from openai.types import CompletionUsage as OpenAICompletionUsage
from openai.types import Reasoning, ResponseFormatText
from openai.types.chat import (
    ChatCompletion,
    ChatCompletionMessage,
    ChatCompletionMessageToolCall,
    ChatCompletionSystemMessageParam,
)
from openai.types.chat.chat_completion import Choice
from openai.types.chat.chat_completion_chunk import (
    ChatCompletionChunk,
    ChoiceDelta,
    ChoiceDeltaToolCall,
    ChoiceDeltaToolCallFunction,
)
from openai.types.chat.chat_completion_chunk import Choice as ChoiceChunk
from openai.types.chat.chat_completion_developer_message_param import (
    ChatCompletionDeveloperMessageParam,
)
from openai.types.chat.chat_completion_message_tool_call import (
    Function as FunctionDuringCall,
)
from openai.types.completion_usage import (
    CompletionTokensDetails,
    PromptTokensDetails,
)
from openai.types.responses.function_tool import FunctionTool
from openai.types.responses.response import Response
from openai.types.responses.response_function_tool_call import (
    ResponseFunctionToolCall,
)
from openai.types.responses.response_input_item_param import (
    ResponseInputItemParam,
)
from openai.types.responses.response_output_message import ResponseOutputMessage
from openai.types.responses.response_output_refusal import ResponseOutputRefusal
from openai.types.responses.response_output_text import ResponseOutputText
from openai.types.responses.response_reasoning_item import (
    ResponseReasoningItem,
    Summary,
)
from openai.types.responses.response_text_config import ResponseTextConfig
from openai.types.responses.response_text_config_param import (
    ResponseTextConfigParam,
)
from openai.types.responses.response_usage import (
    InputTokensDetails,
    OutputTokensDetails,
    ResponseUsage,
)
from openai.types.shared_params.response_format_json_schema import (
    ResponseFormatJSONSchema,
)
from pydantic import BaseModel, Field

from conatus import action
from conatus.actions.preloaded.html_actions import (
    get_attributes_from_list,
    html_find_all,
    html_full_view,
    html_view_slice,
)
from conatus.actions.preloaded.standard_actions import terminate
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentReasoningPart,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AssistantAIMessage,
    SystemAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, AIToolSpecification
from conatus.models.inputs_outputs.response import (
    AIResponse,
)
from conatus.models.inputs_outputs.tool_calls import AIToolCall, CUScroll
from conatus.models.inputs_outputs.usage import CompletionUsage
from conatus.runtime.variable import RuntimeVariable

if TYPE_CHECKING:
    from openai.types.responses.response_computer_tool_call_param import (
        ResponseComputerToolCallParam,
    )
    from openai.types.responses.response_function_tool_call_param import (
        ResponseFunctionToolCallParam,
    )

    from conatus_common.common_types import JSONType


if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )


@action
def action_with_multiple_returns(x: int) -> tuple[int, str]:  # pragma: no cover
    return x, str(x)


original_prompt = AIPrompt(
    messages=[
        UserAIMessage(
            content=(
                "call of these functions with made-up arguments "
                "(this is for testing)"
            ),
            role="user",
        )
    ],
    tools=[
        AIToolSpecification(
            name="html_find_all",
            json_schema_pydantic_model=(
                html_find_all._pydantic_models.json_schema
            ),
            strict_mode=html_find_all.strict_mode,
        ),
        AIToolSpecification(
            name="get_attributes_from_list",
            json_schema_pydantic_model=(
                get_attributes_from_list._pydantic_models.json_schema
            ),
            strict_mode=get_attributes_from_list.strict_mode,
        ),
        AIToolSpecification(
            name="html_view_slice",
            json_schema_pydantic_model=(
                html_view_slice._pydantic_models.json_schema
            ),
            strict_mode=html_view_slice.strict_mode,
        ),
        AIToolSpecification(
            name="html_full_view",
            json_schema_pydantic_model=(
                html_full_view._pydantic_models.json_schema
            ),
            strict_mode=html_full_view.strict_mode,
        ),
        AIToolSpecification(
            name="action_with_multiple_returns",
            json_schema_pydantic_model=(
                action_with_multiple_returns._pydantic_models.json_schema
            ),
            strict_mode=action_with_multiple_returns.strict_mode,
        ),
        AIToolSpecification(
            name="terminate",
            json_schema_pydantic_model=terminate(
                expected_outputs=OrderedDict(
                    output_str_0=(str, "The first output of the action.")
                )
            )._pydantic_models.json_schema,
            strict_mode=True,
        ),
    ],
)

THIS_FOLDER = Path(__file__).parent
with (THIS_FOLDER / "openai_json_schema.json").open("r") as file:
    openai_json_schema = cast(
        "list[dict[str, JSONType]]",
        json.load(file),
    )

openai_user_messages_cc = [
    {
        "role": "user",
        "content": (
            "call of these functions with made-up arguments"
            " (this is for testing)"
        ),
    }
]

openai_user_messages_response = [
    {
        "content": [
            {
                "text": (
                    "call of these functions with made-up arguments "
                    "(this is for testing)"
                ),
                "type": "input_text",
            }
        ],
        "role": "user",
        "type": "message",
    }
]

original_prompt_no_tool_calls = AIPrompt(
    messages=[
        UserAIMessage(
            content="What is the sum of 2222 and 3828? Think before speaking.",
            role="user",
        )
    ],
    tools=None,
)

prompt_with_previous_and_new_messages = AIPrompt(
    previous_messages=[
        UserAIMessage(
            content="What is the sum of 2222 and 3828? Think before speaking.",
            role="user",
        )
    ],
    new_messages=[
        UserAIMessage(
            content="Do it again.",
            role="user",
        )
    ],
    previous_messages_id="id_00000",
)

openai_mock_response_with_tool_calls_cc = ChatCompletion(
    id="chatcmpl-An7WrjbvJenb8LUCSZediqfxyztFq",
    choices=[
        Choice(
            finish_reason="tool_calls",
            index=0,
            logprobs=None,
            message=ChatCompletionMessage(
                content=None,
                refusal=None,
                role="assistant",
                audio=None,
                function_call=None,
                tool_calls=[
                    ChatCompletionMessageToolCall(
                        id="call_fFJrGy23w1drgs1gFwNaCLM9",
                        function=FunctionDuringCall(
                            arguments=(
                                '{"html": "<<var:test_var0>>", '
                                '"class_": "sampleClass", '
                                '"href": "sampleHref", '
                                '"id": "sampleId", '
                                '"tag": "div", '
                                '"attrs_pairs": ["attribute", "value"], '
                                '"treat_as_regex": ["id"]}'
                            ),
                            name="html_find_all",
                        ),
                        type="function",
                    ),
                    ChatCompletionMessageToolCall(
                        id="call_6kQ5OsrTSFub7PIqIdDngGFZ",
                        function=FunctionDuringCall(
                            arguments=(
                                '{"elements": "<<var:test_var0>>", '
                                '"attr": "href"}'
                            ),
                            name="get_attributes_from_list",
                        ),
                        type="function",
                    ),
                    ChatCompletionMessageToolCall(
                        id="call_q6RPYidhULetVxxQhNoCtp6g",
                        function=FunctionDuringCall(
                            arguments=(
                                '{"elements": "<<var:test_var0>>", '
                                '"start": 0, "end": 5}'
                            ),
                            name="html_view_slice",
                        ),
                        type="function",
                    ),
                    ChatCompletionMessageToolCall(
                        id="call_Yo10hgUxBzgzKJ9XhYoJgsyE",
                        function=FunctionDuringCall(
                            arguments=(
                                '{"elements": "<<var:test_var0>>", '
                                '"nth_element": 2}'
                            ),
                            name="html_full_view",
                        ),
                        type="function",
                    ),
                    ChatCompletionMessageToolCall(
                        id="call_fLmjXLJt6DrN7OTvLH8eRDYe",
                        function=FunctionDuringCall(
                            arguments=(
                                '{"output_str_0": '
                                '"This is just a test termination."}'
                            ),
                            name="terminate",
                        ),
                        type="function",
                    ),
                ],
            ),
        )
    ],
    created=1736270377,
    model="gpt-4o-2024-08-06",
    object="chat.completion",
    service_tier=None,
    system_fingerprint="fp_5f20662549",
    usage=OpenAICompletionUsage(
        completion_tokens=175,
        prompt_tokens=1479,
        total_tokens=1654,
        completion_tokens_details=CompletionTokensDetails(
            accepted_prediction_tokens=0,
            audio_tokens=0,
            reasoning_tokens=0,
            rejected_prediction_tokens=0,
        ),
        prompt_tokens_details=PromptTokensDetails(
            audio_tokens=0, cached_tokens=1408
        ),
    ),
)

mock_response_with_tool_calls_after_processing = AIResponse(
    prompt=original_prompt,
    message_received=AssistantAIMessage(
        content=[
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_fFJrGy23w1drgs1gFwNaCLM9",
                    name="html_find_all",
                    returned_arguments=(
                        '{"html": "<<var:test_var0>>", '
                        '"class_": "sampleClass", "href": "sampleHref", '
                        '"id": "sampleId", "tag": "div", '
                        '"attrs_pairs": ["attribute", "value"], '
                        '"treat_as_regex": ["id"]}'
                    ),
                    type="function",
                ),
                type="tool_call",
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_6kQ5OsrTSFub7PIqIdDngGFZ",
                    name="get_attributes_from_list",
                    returned_arguments=(
                        '{"elements": "<<var:test_var0>>", "attr": "href"}'
                    ),
                    type="function",
                ),
                type="tool_call",
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_q6RPYidhULetVxxQhNoCtp6g",
                    name="html_view_slice",
                    returned_arguments=(
                        '{"elements": "<<var:test_var0>>", '
                        '"start": 0, "end": 5}'
                    ),
                    type="function",
                ),
                type="tool_call",
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_Yo10hgUxBzgzKJ9XhYoJgsyE",
                    name="html_full_view",
                    returned_arguments=(
                        '{"elements": "<<var:test_var0>>", "nth_element": 2}'
                    ),
                    type="function",
                ),
                type="tool_call",
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_fLmjXLJt6DrN7OTvLH8eRDYe",
                    name="terminate",
                    returned_arguments=(
                        '{"output_str_0": "This is just a test termination."}'
                    ),
                    type="function",
                ),
                type="tool_call",
            ),
        ],
        refusal=None,
        role="assistant",
    ),
    finish_reason="tool_calls",
    usage=CompletionUsage(
        prompt_tokens=1479,
        completion_tokens=175,
        total_tokens=1654,
        cached_used_tokens=1408,
        extra_fields={
            "accepted_prediction_tokens": 0,
            "rejected_prediction_tokens": 0,
            "reasoning_tokens": 0,
            "cached_tokens": 1408,
        },
        usage_was_never_given=False,
    ),
    uid="chatcmpl-An7WrjbvJenb8LUCSZediqfxyztFq",
)


mock_response_with_tool_calls_response = Response(
    id="resp_67d223e241c081908bd1dxxxxx16029939443b3a",
    created_at=1741824994.0,
    error=None,
    incomplete_details=None,
    instructions=None,
    metadata={},
    model="o1-2024-12-17",
    object="response",
    output=[
        ResponseReasoningItem(
            id="rs_67d223e47b5481909889xxxxxx0e16029939443b3a",
            summary=[
                Summary(text="Let me use the tool...", type="summary_text")
            ],
            type="reasoning",
            status=None,
        ),
        ResponseFunctionToolCall(
            id="fc_67d223e4de008190b5707d14xxxxxx029939443b3a",
            arguments='{"location":"Tunis, Tunisia","unit":"c"}',
            call_id="call_VvTaltb7Oxxxxxpjsw8d",
            name="get_weather",
            type="function_call",
            status="completed",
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
                            "The city and state e.g. San Francisco, CA"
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
    max_output_tokens=None,
    previous_response_id=None,
    reasoning=Reasoning(effort="medium", generate_summary=None),
    status="completed",
    text=ResponseTextConfig(format=ResponseFormatText(type="text")),
    truncation="disabled",
    usage=ResponseUsage(
        input_tokens=140,
        output_tokens=150,
        output_tokens_details=OutputTokensDetails(reasoning_tokens=128),
        total_tokens=290,
        input_tokens_details=InputTokensDetails(cached_tokens=100),
    ),
    user=None,
)

mock_response_with_tool_calls_after_processing_response = AIResponse(
    prompt=original_prompt,
    message_received=AssistantAIMessage(
        content=[
            AssistantAIMessageContentReasoningPart(
                reasoning="Let me use the tool...",
                uid="rs_67d223e47b5481909889xxxxxx0e16029939443b3a",
                type="reasoning",
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_VvTaltb7Oxxxxxpjsw8d",
                    name="get_weather",
                    returned_arguments=(
                        '{"location":"Tunis, Tunisia","unit":"c"}'
                    ),
                    type="function",
                ),
                uid="fc_67d223e4de008190b5707d14xxxxxx029939443b3a",
                type="tool_call",
            ),
        ],
        refusal=None,
        role="assistant",
    ),
    finish_reason="tool_calls",
    usage=CompletionUsage(
        model_name=None,
        prompt_tokens=140,
        completion_tokens=150,
        total_tokens=290,
        cached_used_tokens=100,
        extra_fields={"reasoning_tokens": 128},
        usage_was_never_given=False,
    ),
    uid="resp_67d223e241c081908bd1dxxxxx16029939443b3a",
)

mock_response_with_reasoning = Response(
    id="resp_67d22e7562fxxxxxxxc14b4e06e38826f1b41563",
    created_at=1741827701.0,
    error=None,
    incomplete_details=None,
    instructions=None,
    metadata={},
    model="o1-2024-12-17",
    object="response",
    output=[
        ResponseReasoningItem(
            id="rs_67d22e777194819087xxxxxe38826f1b41563",
            summary=[],
            type="reasoning",
            status=None,
        ),
        ResponseOutputMessage(
            id="msg_67d22e780bcc8xxxxx6e38826f1b41563",
            content=[
                ResponseOutputText(
                    annotations=[],
                    text="It s currently around 20°C (cloudy) in Panama today.",
                    type="output_text",
                ),
                ResponseOutputRefusal(
                    refusal="Never ask!",
                    type="refusal",
                ),
            ],
            role="assistant",
            status="completed",
            type="message",
        ),
    ],
    parallel_tool_calls=True,
    temperature=1.0,
    tool_choice="auto",
    tools=[],
    top_p=1.0,
    max_output_tokens=10000,
    previous_response_id=None,
    reasoning=Reasoning(effort="medium", generate_summary=None),
    status="completed",
    text=ResponseTextConfig(format=ResponseFormatText(type="text")),
    truncation="disabled",
    usage=ResponseUsage(
        input_tokens=181,
        output_tokens=145,
        output_tokens_details=OutputTokensDetails(reasoning_tokens=128),
        total_tokens=326,
        input_tokens_details=InputTokensDetails(cached_tokens=140),
    ),
    user=None,
)

converted_ai_message_response = AssistantAIMessage(
    content=[
        AssistantAIMessageContentReasoningPart(
            reasoning="",
            uid="rs_67d22e777194819087xxxxxe38826f1b41563",
            type="reasoning",
        ),
        AssistantAIMessageContentTextPart(
            text="It s currently around 20\xb0C (cloudy) in Panama today.",
            uid="msg_67d22e780bcc8xxxxx6e38826f1b41563",
            type="text",
        ),
        AssistantAIMessageContentRefusalPart(
            refusal="Never ask!",
            uid="msg_67d22e780bcc8xxxxx6e38826f1b41563",
            type="refusal",
        ),
    ],
    refusal="Never ask!",
    role="assistant",
)


mock_response_with_tool_calls = AIResponse(
    prompt=original_prompt,
    message_received=AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(text="", type="text"),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_6TZcb",
                    name="html_find_all",
                    returned_arguments=(
                        '{"html": "<<var:test_var0>>", '
                        '"class_": null, "href": null, "id": null, '
                        '"tag": null, "attrs_pairs": null, '
                        '"treat_as_regex": null}'
                    ),
                    type="function",
                ),
                type="tool_call",
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_qigY",
                    name="get_attributes_from_list",
                    returned_arguments=(
                        '{"elements": "<<var:test_var0>>", "attr": "href"}'
                    ),
                    type="function",
                ),
                type="tool_call",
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
                ),
                type="tool_call",
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_Tdy32",
                    name="html_full_view",
                    returned_arguments=(
                        '{"elements": "<<var:test_var0>>", "nth_element": 0}'
                    ),
                    type="function",
                ),
                type="tool_call",
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_sHSt8",
                    name="terminate",
                    returned_arguments=(
                        '{"output_str_0": "Test termination with'
                        ' sample output."}'
                    ),
                    type="function",
                ),
                type="tool_call",
            ),
        ],
        refusal=None,
        role="assistant",
    ),
    finish_reason="tool_calls",
    usage=CompletionUsage(
        prompt_tokens=1479,
        completion_tokens=167,
        total_tokens=1646,
        usage_was_never_given=False,
    ),
)


response_with_code_snippet = """
Yeah, of course. Here's the code:

```python
def another_action_with_multiple_returns(x: int) -> tuple[int, str]:
    return x, str(x)
```

Here's another one:

```
def no_language_but_its_ok():
    pass
```

This is not valid:

```ruby
def this_should_not_be_included():
    pass
```
"""

mock_response_with_code_snippet = AIResponse(
    prompt=AIPrompt(
        messages=[
            UserAIMessage(
                content=(
                    "What is the sum of 2222 and 3828? Think before speaking."
                ),
                role="user",
            )
        ],
    ),
    message_received=AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text=response_with_code_snippet,
                type="text",
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="call_6TZcb",
                    name="action_with_multiple_returns",
                    returned_arguments='{"x": 10}',
                    type="function",
                ),
                type="tool_call",
            ),
        ],
        refusal=None,
        role="assistant",
    ),
    finish_reason="stop",
    usage=CompletionUsage(
        prompt_tokens=1479,
        completion_tokens=167,
        total_tokens=1646,
        usage_was_never_given=False,
    ),
)

mock_response_with_tool_calls_tool_responses = [
    ToolResponseAIMessage(
        tool_name="html_find_all",
        content={"success": True},
        role="tool",
        tool_call_id="call_6TZcb",
        success=True,
    ),
    ToolResponseAIMessage(
        tool_name="get_attributes_from_list",
        content={"success": True},
        role="tool",
        tool_call_id="call_qigY",
        success=True,
    ),
    ToolResponseAIMessage(
        tool_name="html_view_slice",
        content={"success": True},
        role="tool",
        tool_call_id="call_ZsJ",
        success=True,
    ),
    ToolResponseAIMessage(
        tool_name="html_full_view",
        content={"success": True},
        role="tool",
        tool_call_id="call_Tdy32",
        success=True,
    ),
    ToolResponseAIMessage(
        tool_name="terminate",
        content={"success": True},
        role="tool",
        tool_call_id="call_sHSt8",
        success=True,
    ),
]

system_openai_prompt_with_image = SystemAIMessage(
    content=("you should try to identify things in an image."),
    role="system",
)

openai_prompt_with_image = AIPrompt(
    messages=[
        UserAIMessage(
            content=[
                UserAIMessageContentTextPart(
                    text="what's in this image?",
                ),
                UserAIMessageContentImagePart(
                    image_data="https://www.economist.com/cdn-cgi/image/width=1424,quality=80,format=auto/content-assets/images/20250104_WBP501.jpg",
                    is_base64=False,
                    detail="high",
                ),
            ],
        ),
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text=(
                        "The image shows several people dressed in inflatable "
                        "pink unicorn costumes. They have colorful manes and "
                        "tails, with horns on their heads, and are walking down"
                        " a street at night. The scene is lit by streetlights, "
                        "and there are other people and buildings in the "
                        "background."
                    ),
                    type="text",
                    uid="msg_67d22cce83xxxxx2a5e9",
                )
            ],
            refusal=None,
            role="assistant",
        ),
    ]
)


converted_openai_prompt_with_image_cc: list[
    dict[str, str | list[dict[str, str | dict[str, str]]]]
] = [
    {
        "role": "user",
        "content": [
            {"text": "what's in this image?", "type": "text"},
            {
                "image_url": {
                    "url": "https://www.economist.com/cdn-cgi/image/width=1424,quality=80,format=auto/content-assets/images/20250104_WBP501.jpg",
                    "detail": "high",
                },
                "type": "image_url",
            },
        ],
    },
    {
        "role": "assistant",
        "content": [
            {
                "text": (
                    "The image shows several people dressed in inflatable "
                    "pink unicorn costumes. They have colorful manes and "
                    "tails, with horns on their heads, and are walking down "
                    "a street at night. The scene is lit by streetlights, "
                    "and there are other people and buildings in the "
                    "background."
                ),
                "type": "text",
            }
        ],
    },
]

converted_openai_prompt_with_image_response: list[ResponseInputItemParam] = [
    {
        "content": [
            {"text": "what's in this image?", "type": "input_text"},
            {
                "image_url": "https://www.economist.com/cdn-cgi/image/width=1424,quality=80,format=auto/content-assets/images/20250104_WBP501.jpg",
                "type": "input_image",
                "detail": "high",
            },
        ],
        "role": "user",
        "type": "message",
    },
    {
        "content": [
            {
                "text": (
                    "The image shows several people dressed in inflatable "
                    "pink unicorn costumes. They have colorful manes and "
                    "tails, with horns on their heads, and are walking down "
                    "a street at night. The scene is lit by streetlights, "
                    "and there are other people and buildings in the "
                    "background."
                ),
                "type": "output_text",
                "annotations": [],
            }
        ],
        "role": "assistant",
        "type": "message",
        "id": "msg_67d22cce83xxxxx2a5e9",
        "status": "completed",
    },
]


openai_prompt_with_simple_message = AIPrompt(
    messages=[
        UserAIMessage(
            content=[
                UserAIMessageContentTextPart(
                    text="what's in this image?",
                ),
            ],
        ),
    ]
)

converted_openai_prompt_with_system_message_cc: list[
    dict[str, str | list[dict[str, str]]]
] = [
    {
        "role": "user",
        "content": [{"text": "what's in this image?", "type": "text"}],
    },
]

openai_prompt_with_tool_response = AIPrompt(
    messages=[
        UserAIMessage(content="What is the sum of 2222 and 3828?", role="user"),
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(text="", type="text"),
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        call_id="call_QunpyNoScOi4ua77hmTlRUpW",
                        name="sum_of_two_numbers",
                        returned_arguments='{"a":2222,"b":3828}',
                        type="function",
                    ),
                    type="tool_call",
                ),
            ],
            refusal=None,
            role="assistant",
        ),
        ToolResponseAIMessage(
            tool_name="sum_of_two_numbers",
            content={"result": 6050},
            role="tool",
            tool_call_id="call_QunpyNoScOi4ua77hmTlRUpW",
            success=True,
        ),
    ]
)

converted_openai_prompt_with_tool_response_cc = [
    {"role": "user", "content": "What is the sum of 2222 and 3828?"},
    {
        "role": "assistant",
        "content": [{"text": "", "type": "text"}],
        "tool_calls": [
            {
                "id": "call_QunpyNoScOi4ua77hmTlRUpW",
                "type": "function",
                "function": {
                    "name": "sum_of_two_numbers",
                    "arguments": '{"a":2222,"b":3828}',
                },
            }
        ],
    },
    {
        "role": "tool",
        "content": '{"result": 6050}',
        "tool_call_id": "call_QunpyNoScOi4ua77hmTlRUpW",
    },
]


def make_openai_prompt_with_tool_response_response(
    tool_call_type: Literal["function", "computer_use"],
) -> AIPrompt:
    """Make an OpenAI prompt with tool response response."""
    tool_call = (
        AIToolCall(
            call_id="call_fi3rafBxxxx6XYcALSfcn",
            name="get_weather",
            returned_arguments='{"location":"Panama","unit":"c"}',
        )
        if tool_call_type == "function"
        else CUScroll(
            environment="browser",
            environment_variable=RuntimeVariable(
                name="dummy",
                value="dummy",
            ),
            start_xy=(100, 100),
            distance_xy=(200, 200),
            call_id="call_fi3rafBxxxx6XYcALSfcn",
        )
    )
    return AIPrompt(
        messages=[
            UserAIMessage(
                content="what's the weather in Panama today",
                role="user",
            ),
            AssistantAIMessage(
                content=[
                    AssistantAIMessageContentReasoningPart(
                        reasoning="Using tool to get weather in Panama",
                        type="reasoning",
                        uid="rs_67d22e3369488190xxxxx06e38826f1b41563",
                    ),
                    AssistantAIMessageContentToolCallPart(
                        tool_call=tool_call,
                        uid="fc_67d22bfe0xxxxxe6bb6c59f2a5e9",
                    ),
                ],
                refusal=None,
                role="assistant",
            ),
            ToolResponseAIMessage(
                tool_name="get_weather",
                content={"weather": 20, "comment": "cloudy"},
                role="tool",
                tool_call_id="call_fi3rafBxxxx6XYcALSfcn",
                success=True,
            ),
            AssistantAIMessage(
                content=[
                    AssistantAIMessageContentTextPart(
                        text=(
                            "The weather in Panama today is cloudy"
                            " with a temperature of 20°C."
                        ),
                        type="text",
                        uid="msg_67d22cce83xxxxxe61671f09e6bb6c59f2a5e9",
                    ),
                ],
                refusal=None,
            ),
        ]
    )


openai_prompt_with_tool_response_response = (
    make_openai_prompt_with_tool_response_response(tool_call_type="function")
)

openai_prompt_with_tool_response_computer_use_response = (
    make_openai_prompt_with_tool_response_response(
        tool_call_type="computer_use"
    )
)


def make_openai_prompt_with_tool_response_response_cc(
    tool_call_type: Literal["function", "computer_use"],
) -> list[ResponseInputItemParam]:
    """Make a converted OpenAI prompt with tool response response."""
    fn_tool_call: ResponseFunctionToolCallParam = {
        "type": "function_call",
        "call_id": "call_fi3rafBxxxx6XYcALSfcn",
        "name": "get_weather",
        "arguments": '{"location":"Panama","unit":"c"}',
        "id": "fc_67d22bfe0xxxxxe6bb6c59f2a5e9",
        "status": "completed",
    }
    cu_tool_call: ResponseComputerToolCallParam = {
        "type": "computer_call",
        "call_id": "call_fi3rafBxxxx6XYcALSfcn",
        "id": "fc_67d22bfe0xxxxxe6bb6c59f2a5e9",
        "status": "completed",
        "action": {
            "type": "scroll",
            "scroll_x": 200,
            "scroll_y": 200,
            "x": 100,
            "y": 100,
        },
        "pending_safety_checks": [],
    }
    tool_call = fn_tool_call if tool_call_type == "function" else cu_tool_call
    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "input_text",
                    "text": "what's the weather in Panama today",
                }
            ],
            "type": "message",
        },
        {
            "type": "reasoning",
            "summary": [
                {
                    "type": "summary_text",
                    "text": "Using tool to get weather in Panama",
                }
            ],
            "id": "rs_67d22e3369488190xxxxx06e38826f1b41563",
        },
        tool_call,
        {
            "type": "function_call_output",
            "call_id": "call_fi3rafBxxxx6XYcALSfcn",
            "output": '{"weather": 20, "comment": "cloudy"}',
            "status": "completed",
        },
        {
            "role": "assistant",
            "content": [
                {
                    "annotations": [],
                    "type": "output_text",
                    "text": (
                        "The weather in Panama today is cloudy"
                        " with a temperature of 20°C."
                    ),
                }
            ],
            "id": "msg_67d22cce83xxxxxe61671f09e6bb6c59f2a5e9",
            "status": "completed",
            "type": "message",
        },
    ]


converted_openai_prompt_with_tool_response_response: list[
    ResponseInputItemParam
] = make_openai_prompt_with_tool_response_response_cc(tool_call_type="function")

converted_openai_prompt_with_tool_response_computer_use_response: list[
    ResponseInputItemParam
] = make_openai_prompt_with_tool_response_response_cc(
    tool_call_type="computer_use"
)

openai_prompt_with_reasoning = AIPrompt(
    messages=[
        UserAIMessage(content="What is the sum of 2222 and 3828?", role="user"),
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentReasoningPart(
                    reasoning="Doing math...",
                    type="reasoning",
                ),
                AssistantAIMessageContentTextPart(
                    text="The sum of 2222 and 3828 is 6050.", type="text"
                ),
            ],
            refusal=None,
            role="assistant",
        ),
    ]
)

converted_openai_prompt_with_reasoning_cc: list[
    dict[str, str | list[dict[str, str]]]
] = [
    {"role": "user", "content": "What is the sum of 2222 and 3828?"},
    {
        "role": "assistant",
        "content": [
            {"text": "<thinking>Doing math...</thinking>", "type": "text"},
            {"text": "The sum of 2222 and 3828 is 6050.", "type": "text"},
        ],
    },
]

openai_prompt_with_refusal = AIPrompt(
    messages=[
        UserAIMessage(content="What is the sum of 2222 and 3828?", role="user"),
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentRefusalPart(
                    refusal="I'm sorry, I can't do that.", type="refusal"
                ),
            ],
            refusal=None,
            role="assistant",
        ),
    ]
)

converted_openai_prompt_with_refusal_cc: list[
    dict[str, str | list[dict[str, str]]]
] = [
    {"role": "user", "content": "What is the sum of 2222 and 3828?"},
    {
        "role": "assistant",
        "content": [
            {"refusal": "I'm sorry, I can't do that.", "type": "refusal"}
        ],
    },
]

converted_openai_prompt_with_refusal_response = [
    {
        "content": [
            {
                "text": "What is the sum of 2222 and 3828?",
                "type": "input_text",
            }
        ],
        "role": "user",
        "type": "message",
    },
    {
        "content": [
            {"refusal": "I'm sorry, I can't do that.", "type": "refusal"}
        ],
        "role": "assistant",
        "type": "message",
        "id": "",
        "status": "completed",
    },
]

openai_mock_response_no_tool_calls_cc = ChatCompletion(
    id="chatcmpl-An8sQSzPRmQUEOAJWyERlTv0USfzK",
    choices=[
        Choice(
            finish_reason="stop",
            index=0,
            logprobs=None,
            message=ChatCompletionMessage(
                content="The sum of 2222 and 3828 is 6050.",
                refusal=None,
                role="assistant",
                audio=None,
                function_call=None,
                tool_calls=None,
            ),
        )
    ],
    created=1736275558,
    model="gpt-4o-2024-08-06",
    object="chat.completion",
    service_tier=None,
    system_fingerprint="fp_d28bcae782",
    usage=OpenAICompletionUsage(
        completion_tokens=16,
        prompt_tokens=24,
        total_tokens=40,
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
)

mock_response_no_tool_calls_after_processing = AIResponse(
    prompt=AIPrompt(
        messages=[
            UserAIMessage(
                content=(
                    "What is the sum of 2222 and 3828? Think before speaking."
                ),
                role="user",
            )
        ],
    ),
    message_received=AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text="The sum of 2222 and 3828 is 6050.", type="text"
            )
        ],
        refusal=None,
        role="assistant",
    ),
    finish_reason="stop",
    usage=CompletionUsage(
        prompt_tokens=24,
        completion_tokens=16,
        total_tokens=40,
        cached_used_tokens=0,
        extra_fields={
            "accepted_prediction_tokens": 0,
            "rejected_prediction_tokens": 0,
            "reasoning_tokens": 0,
            "cached_tokens": 0,
        },
        usage_was_never_given=False,
    ),
    uid="chatcmpl-An8sQSzPRmQUEOAJWyERlTv0USfzK",
)

# This is a highly simplified mock of the OpenAI response stream.
# In practice, it's much longer.
mock_message_stream_chunks_cc = [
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


# Mock output schemas


class ViolationCategory(str, Enum):
    SEXUAL = "sexual"
    VIOLENCE = "violence"
    SELF_HARM = "self_harm"


class ContentCompliance(BaseModel):
    violates: bool = Field(
        description="Indicates whether the content violates policies."
    )
    violation_categories: list[ViolationCategory] = Field(
        description="Categories under which the content violates policies."
    )
    violation_reason: str = Field(
        description="Explanation of why the content violates policies."
    )


def convert_output_schema_from_response_to_cc(
    response: ResponseTextConfigParam,
) -> ResponseFormatJSONSchema:
    fmt = response.get("format")
    if fmt is None or fmt.get("type") != "json_schema":  # pragma: no cover
        msg = "Format is not a json schema"
        raise ValueError(msg)
    assert fmt["type"] == "json_schema"
    return ResponseFormatJSONSchema(
        type="json_schema",
        json_schema={
            "name": fmt.get("name", ""),
            "description": fmt.get("description", ""),
            "schema": fmt["schema"],
            "strict": fmt.get("strict", True),
        },
    )


content_compliance_base_model_schema_response: ResponseTextConfigParam = {
    "format": {
        "type": "json_schema",
        "name": "ContentCompliance",
        "description": "<No description>",
        "schema": {
            "properties": {
                "violates": {
                    "description": (
                        "Indicates whether the content violates policies."
                    ),
                    "title": "Violates",
                    "type": "boolean",
                },
                "violation_categories": {
                    "title": "Violation Categories",
                    "description": (
                        "Categories under which the content violates policies."
                    ),
                    "items": {"$ref": "#/$defs/ViolationCategory"},
                    "type": "array",
                },
                "violation_reason": {
                    "title": "Violation Reason",
                    "description": (
                        "Explanation of why the content violates policies."
                    ),
                    "type": "string",
                },
            },
            "required": [
                "violates",
                "violation_categories",
                "violation_reason",
            ],
            "type": "object",
            "$defs": {
                "ViolationCategory": {
                    "title": "ViolationCategory",
                    "enum": ["sexual", "violence", "self_harm"],
                    "type": "string",
                }
            },
            "additionalProperties": False,
        },
        "strict": True,
    }
}

content_compliance_base_model_schema_cc: ResponseFormatJSONSchema = (
    convert_output_schema_from_response_to_cc(
        content_compliance_base_model_schema_response
    )
)


class ContentComplianceAsTD(TypedDict):
    """Content compliance. TypedDict version."""

    violates: bool
    """Indicates whether the content violates policies."""
    violation_categories: list[ViolationCategory]
    """Categories under which the content violates policies."""
    violation_reason: str
    """Explanation of why the content violates policies."""


content_compliance_td_model_schema_response: ResponseTextConfigParam = {
    "format": {
        "type": "json_schema",
        "name": "ContentComplianceAsTD",
        "description": "Content compliance. TypedDict version.",
        "schema": {
            "properties": {
                "violates": {"title": "Violates", "type": "boolean"},
                "violation_categories": {
                    "title": "Violation Categories",
                    "items": {"$ref": "#/$defs/ViolationCategory"},
                    "type": "array",
                },
                "violation_reason": {
                    "title": "Violation Reason",
                    "type": "string",
                },
            },
            "required": [
                "violates",
                "violation_categories",
                "violation_reason",
            ],
            "type": "object",
            "$defs": {
                "ViolationCategory": {
                    "title": "ViolationCategory",
                    "enum": ["sexual", "violence", "self_harm"],
                    "type": "string",
                }
            },
            "additionalProperties": False,
        },
        "strict": True,
    }
}

content_compliance_td_model_schema_cc: ResponseFormatJSONSchema = (
    convert_output_schema_from_response_to_cc(
        content_compliance_td_model_schema_response
    )
)


@dataclass
class ContentComplianceAsDC:
    """Content compliance. dataclass version."""

    violates: bool
    """Indicates whether the content violates policies."""
    violation_categories: list[ViolationCategory]
    """Categories under which the content violates policies."""
    violation_reason: str
    """Explanation of why the content violates policies."""


content_compliance_dataclass_schema_response: ResponseTextConfigParam = {
    "format": {
        "type": "json_schema",
        "name": "ContentComplianceAsDC",
        "description": "<No description>",
        "schema": {
            "properties": {
                "violates": {"title": "Violates", "type": "boolean"},
                "violation_categories": {
                    "title": "Violation Categories",
                    "items": {"$ref": "#/$defs/ViolationCategory"},
                    "type": "array",
                },
                "violation_reason": {
                    "title": "Violation Reason",
                    "type": "string",
                },
            },
            "required": [
                "violates",
                "violation_categories",
                "violation_reason",
            ],
            "type": "object",
            "$defs": {
                "ViolationCategory": {
                    "title": "ViolationCategory",
                    "enum": ["sexual", "violence", "self_harm"],
                    "type": "string",
                }
            },
            "additionalProperties": False,
        },
        "strict": True,
    }
}

content_compliance_dataclass_list_schema_response: ResponseTextConfigParam = {
    "format": {
        "type": "json_schema",
        "name": "item",
        "description": "<No description>",
        "schema": {
            "properties": {
                "item": {
                    "items": {"$ref": "#/$defs/ContentComplianceAsDC"},
                    "type": "array",
                }
            },
            "required": ["item"],
            "type": "object",
            "$defs": {
                "ContentComplianceAsDC": {
                    "title": "ContentComplianceAsDC",
                    "type": "object",
                    "properties": {
                        "violates": {"title": "Violates", "type": "boolean"},
                        "violation_categories": {
                            "title": "Violation Categories",
                            "items": {"$ref": "#/$defs/ViolationCategory"},
                            "type": "array",
                        },
                        "violation_reason": {
                            "title": "Violation Reason",
                            "type": "string",
                        },
                    },
                    "additionalProperties": False,
                    "required": [
                        "violates",
                        "violation_categories",
                        "violation_reason",
                    ],
                },
                "ViolationCategory": {
                    "title": "ViolationCategory",
                    "enum": ["sexual", "violence", "self_harm"],
                    "type": "string",
                },
            },
            "additionalProperties": False,
        },
        "strict": True,
    }
}

content_compliance_dataclass_schema_cc: ResponseFormatJSONSchema = (
    convert_output_schema_from_response_to_cc(
        content_compliance_dataclass_schema_response
    )
)
content_compliance_dataclass_list_schema_cc: ResponseFormatJSONSchema = (
    convert_output_schema_from_response_to_cc(
        content_compliance_dataclass_list_schema_response
    )
)

content_compliance_markdown = """# AI prompt

<No system message>

## User message

hi

## Output schema

{'$defs': {'ViolationCategory': {'enum': ['sexual', 'violence', 'self_harm'], 'title': 'ViolationCategory', 'type': 'string'}}, 'properties': {'violates': {'title': 'Violates', 'type': 'boolean'}, 'violation_categories': {'items': {'$ref': '#/$defs/ViolationCategory'}, 'title': 'Violation Categories', 'type': 'array'}, 'violation_reason': {'title': 'Violation Reason', 'type': 'string'}}, 'required': ['violates', 'violation_categories', 'violation_reason'], 'title': 'ContentComplianceAsDC', 'type': 'object'}"""  # noqa: E501

openai_system_message_cc = ChatCompletionSystemMessageParam(
    content="You are a helpful assistant.",
    role="system",
)

openai_developer_message_cc = ChatCompletionDeveloperMessageParam(
    content="You are a helpful assistant.",
    role="developer",
)
