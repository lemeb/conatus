# pyright: reportPrivateUsage=false
import json
from collections import OrderedDict
from pathlib import Path
from typing import TYPE_CHECKING, cast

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
    Function as FunctionDuringCall,
)
from openai.types.completion_usage import (
    CompletionTokensDetails,
    PromptTokensDetails,
)

from conatus.actions import action
from conatus.actions.preloaded.html_actions import (
    get_attributes_from_list,
    html_find_all,
    html_full_view,
    html_view_slice,
)
from conatus.actions.preloaded.standard_actions import terminate
from conatus.models.messages import (
    AIPrompt,
    AIResponse,
    AIToolCall,
    AIToolSpecification,
    AssistantAIMessage,
    AssistantAIMessageContentReasoningPart,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    CompletionUsage,
    DeveloperAIMessage,
    SystemAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)

if TYPE_CHECKING:
    from conatus.utils.common_types import JSONType


@action
def action_with_multiple_returns(x: int) -> tuple[int, str]:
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
        ),
        AIToolSpecification(
            name="get_attributes_from_list",
            json_schema_pydantic_model=(
                get_attributes_from_list._pydantic_models.json_schema
            ),
        ),
        AIToolSpecification(
            name="html_view_slice",
            json_schema_pydantic_model=(
                html_view_slice._pydantic_models.json_schema
            ),
        ),
        AIToolSpecification(
            name="html_full_view",
            json_schema_pydantic_model=(
                html_full_view._pydantic_models.json_schema
            ),
        ),
        AIToolSpecification(
            name="action_with_multiple_returns",
            json_schema_pydantic_model=(
                action_with_multiple_returns._pydantic_models.json_schema
            ),
        ),
        AIToolSpecification(
            name="terminate",
            json_schema_pydantic_model=terminate(
                expected_outputs=OrderedDict(
                    output_str_0=str,
                )
            )._pydantic_models.json_schema,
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
    messages_sent=[
        UserAIMessage(
            content=(
                "call of these functions with made-up arguments "
                "(this is for testing)"
            ),
            role="user",
        )
    ],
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
        extra_fields={
            "accepted_prediction_tokens": 0,
            "rejected_prediction_tokens": 0,
            "reasoning_tokens": 0,
            "cached_tokens": 1408,
        },
    ),
    uid="chatcmpl-An7WrjbvJenb8LUCSZediqfxyztFq",
)

mock_response_with_tool_calls = AIResponse(
    messages_sent=[
        UserAIMessage(
            content=(
                "call of these functions with made-up"
                " arguments (this is for testing)"
            ),
            role="user",
        )
    ],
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
    messages_sent=[
        UserAIMessage(
            content="What is the sum of 2222 and 3828? Think before speaking.",
            role="user",
        )
    ],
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
        content='{"success": true}',
        role="tool",
        tool_call_id="call_6TZcb",
    ),
    ToolResponseAIMessage(
        content='{"success": true}',
        role="tool",
        tool_call_id="call_qigY",
    ),
    ToolResponseAIMessage(
        content='{"success": true}',
        role="tool",
        tool_call_id="call_ZsJ",
    ),
    ToolResponseAIMessage(
        content='{"success": true}',
        role="tool",
        tool_call_id="call_Tdy32",
    ),
    ToolResponseAIMessage(
        content='{"success": true}',
        role="tool",
        tool_call_id="call_sHSt8",
    ),
]

openai_prompt_with_image = AIPrompt(
    messages=[
        DeveloperAIMessage(
            content=("you should try to identify things in an image."),
            role="developer",
        ),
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
                )
            ],
            refusal=None,
            role="assistant",
        ),
    ]
)

openai_prompt_with_system_and_dev_prompt = AIPrompt(
    messages=[
        DeveloperAIMessage(
            content=("you should try to identify things in an image."),
            role="developer",
        ),
        SystemAIMessage(
            content=("please? :)"),
            role="system",
        ),
    ]
)


converted_openai_prompt_with_image_cc: list[
    dict[str, str | list[dict[str, str | dict[str, str]]]]
] = [
    {
        "role": "developer",
        "content": "you should try to identify things in an image.",
    },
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

openai_prompt_with_system_prompt = AIPrompt(
    messages=[
        SystemAIMessage(
            content=("you should try to identify things in an image."),
            role="system",
        ),
        UserAIMessage(
            content=[
                UserAIMessageContentTextPart(
                    text="what's in this image?",
                ),
            ],
        ),
    ]
)

converted_openai_prompt_with_system_prompt_cc: list[
    dict[str, str | list[dict[str, str]]]
] = [
    {
        "role": "system",
        "content": "you should try to identify things in an image.",
    },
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
            content="6050",
            role="tool",
            tool_call_id="call_QunpyNoScOi4ua77hmTlRUpW",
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
        "content": "6050",
        "tool_call_id": "call_QunpyNoScOi4ua77hmTlRUpW",
    },
]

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
    messages_sent=[
        UserAIMessage(
            content="What is the sum of 2222 and 3828? Think before speaking.",
            role="user",
        )
    ],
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
