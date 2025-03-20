"""Common fixtures for mock messages."""

from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AssistantAIMessage,
    DeveloperAIMessage,
    SystemAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import (
    AIResponse,
)
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
)

ai_prompt_xxl = AIPrompt(
    messages=[
        DeveloperAIMessage(
            content="This is a developer message.",
            role="developer",
        ),
        SystemAIMessage(
            content="You should try to identify things in an image.",
            role="system",
        ),
        UserAIMessage(content="Hey AI!"),
        UserAIMessage(
            content=[
                UserAIMessageContentTextPart(
                    text="What is the sum of 2222 and 3828?",
                    type="text",
                ),
                UserAIMessageContentImagePart(
                    image_data="https://example.com/image.png",
                    is_base64=False,
                ),
            ],
            role="user",
        ),
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text="Of course!", type="text"
                ),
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
            content='{"result": 6050}',
            role="tool",
            tool_call_id="call_QunpyNoScOi4ua77hmTlRUpW",
            success=True,
        ),
    ]
)

ai_prompt_xxl_all_text = (
    "This is a developer message.\n"
    "You should try to identify things in an image.\n"
    "Hey AI!\n"
    "What is the sum of 2222 and 3828?\n"
    "https://example.com/image.png\n"
    "Of course!"
)

ai_prompt_xxl_to_markdown = """# AI prompt

## Developer message

This is a developer message.

## System message

You should try to identify things in an image.

## User message

Hey AI!

## User message

### User message content part

What is the sum of 2222 and 3828?

### User message image content part

This image is a URL.
https://example.com/image.png

## Assistant message

### Text

Of course!

### Tool call

Name: sum_of_two_numbers
Arguments: {"a":2222,"b":3828}
Tool call ID: call_QunpyNoScOi4ua77hmTlRUpW
UID: None

## Tool response (Success)

Tool call ID: call_QunpyNoScOi4ua77hmTlRUpW

Modified variables: None

```json
{"result": 6050}
```"""


ai_response_xxl = AIResponse(
    prompt=ai_prompt_xxl,
    message_received=AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(text="Of course!", type="text"),
            AssistantAIMessageContentRefusalPart(
                refusal="I'm sorry, I can't do that.",
                type="refusal",
            ),
        ],
        refusal=None,
        role="assistant",
    ),
)

ai_response_xxl_all_text = "Of course!" + "\n" + "I'm sorry, I can't do that."

ai_response_xxl_to_markdown = """# AI prompt

## Developer message

This is a developer message.

## System message

You should try to identify things in an image.

## User message

Hey AI!

## User message

### User message content part

What is the sum of 2222 and 3828?

### User message image content part

This image is a URL.
https://example.com/image.png

## Assistant message

### Text

Of course!

### Tool call

Name: sum_of_two_numbers
Arguments: {"a":2222,"b":3828}
Tool call ID: call_QunpyNoScOi4ua77hmTlRUpW
UID: None

## Tool response (Success)

Tool call ID: call_QunpyNoScOi4ua77hmTlRUpW

Modified variables: None

```json
{"result": 6050}
```

# Message received

## Assistant message

### Text

Of course!

### Refusal

I'm sorry, I can't do that."""
