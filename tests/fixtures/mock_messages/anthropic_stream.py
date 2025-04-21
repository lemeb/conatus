"""
This file contains mock AI responses for testing the Anthropic stream.

Note: To replicate the mock responses with thinking, you can use the
following code:

```python
import json
import anthropic

client = anthropic.Anthropic()

content_for_normal_thinking = "What is 27 * 43?"
content_for_redacted_thinking = "ANTHROPIC_MAGIC_STRING_TRIGGER_REDACTED_THINKING_46C9A13E193C177646C7398A98432ECCCE4C1253D5E2D82641AC0E52CC2876CB"

ASK_FOR_REDACTED_THINKING = True

stream = client.beta.messages.create(
    model="claude-3-7-sonnet-20250219",
    stream=True,
    max_tokens=20000,
    thinking={
        "type": "enabled",
        "budget_tokens": 16000
    },
    messages=[{
        "role": "user",
        "content": (
            content_for_normal_thinking
            if not ASK_FOR_REDACTED_THINKING
            else content_for_redacted_thinking
        )
    }]
)
events = []
for event in stream:
    if event.type == "content_block_start":
        print(f"\nStarting {event.content_block.type} block...")
    elif event.type == "content_block_delta":
        if event.delta.type == "thinking_delta":
            print(f"Thinking: {event.delta.thinking}", end="", flush=True)
        elif event.delta.type == "text_delta":
            print(f"Response: {event.delta.text}", end="", flush=True)
    elif event.type == "content_block_stop":
        print("\nBlock complete.")
    events.append(event)

print(json.dumps([e.model_dump() for e in events]))
```
"""  # noqa: E501

from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentReasoningPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
)
from conatus.models.inputs_outputs.messages import AssistantAIMessage
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.inputs_outputs.tool_calls import AIToolCall
from conatus.models.inputs_outputs.usage import CompletionUsage

# Mock AI response for testing
mock_response = AIResponse(
    prompt=AIPrompt(user="test"),
    message_received=AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text=(
                    "# Current Thinking\n\nI'm starting the task of finding "
                    "relevant nodes that point to police misconduct records "
                    "on the City of Napa police department website. Looking "
                    "at the initial screenshot, I can see we're on the "
                    '"Penal Code Section 832.7 (b)" page, which appears to '
                    "explain the transparency laws requiring certain police "
                    "records to be made public. \n\nI need to thoroughly "
                    "scan the page for links that might lead to actual "
                    "records (PDFs, videos, audio files, etc.). The "
                    "current view shows explanatory text about the law but "
                    "I don't see any obvious record links yet. I'll need "
                    "to scroll through the entire page to find all relevant "
                    "links.\n\nThe instructions emphasize being comprehensive "
                    "and making sure to always use the same `set_of_nodes` "
                    "variable both as input and output when adding nodes to "
                    "the set. I'll methodically scroll through the page, "
                    "pausing at intervals to check for relevant links.\n\n"
                    "# Instructions Feedback\n\nThe clarifying instructions "
                    "are clear and appropriate. I'll follow the suggested "
                    "approach of methodically scanning and scrolling through "
                    "the page.\n\nI'll begin by scrolling down to explore "
                    "what content is available below the current view, since "
                    "I don't see any relevant links on the initial screen."
                ),
                uid=None,
                type="text",
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    name="browser_scroll",
                    returned_arguments=(
                        '{"browser": "<<var:browser>>", "direction": "down", '
                        '"magnitude_px": null, "magnitude_relative": 0.5}'
                    ),
                    call_id="toolu_id123",
                    type="function",
                    requires_local_execution=True,
                    could_be_structured_output=True,
                ),
                uid="toolu_id123",
                type="tool_call",
            ),
        ],
        refusal=None,
        role="assistant",
    ),
    finish_reason="tool_calls",
    usage=CompletionUsage(
        model_name="claude-3-7-sonnet-20250219",
        prompt_tokens=5740,
        completion_tokens=375,
        total_tokens=6115,
        cached_used_tokens=None,
        cached_created_tokens=None,
        extra_fields=None,
        usage_was_never_given=False,
        always_override_previous_usage=False,
    ),
    uid="msg_01P9SBGNTnUfpcshr",
    structured_output=None,
    output_schema_was_converted_to_item_object=False,
)

mock_response_thinking = AIResponse(
    prompt=AIPrompt(user="test"),
    message_received=AssistantAIMessage(
        content=[
            AssistantAIMessageContentReasoningPart(
                reasoning=(
                    "To calculate 27 * 43, I'll multiply these numbers.\\n\\n"
                    "I can do this by breaking it down:\\n"
                    "27 * 43 = (20 + 7) * 43\\n"
                    "        = 20 * 43 + 7 * 43\\n"
                    "        = 860 + 301\\n"
                    "        = 1161\\n\\n"
                    "Let me verify this by doing the multiplication "
                    "directly:\\n\\n"
                    "    27\\n  \\u00d7 43\\n  ----\\n"
                    "    81  (3 \\u00d7 27)\\n"
                    "   840  (40 \\u00d7 27)\\n"
                    "  ----"
                ),
                uid="Er_signature_0",
                is_redacted=False,
                model_name="claude-3-7-sonnet-20250219",
                index=0,
                type="reasoning",
            ),
            AssistantAIMessageContentReasoningPart(
                reasoning="\\n  1161\\n\\nThe answer is 1161.",
                uid="Er_signature_1",
                is_redacted=False,
                model_name="claude-3-7-sonnet-20250219",
                index=1,
                type="reasoning",
            ),
            AssistantAIMessageContentTextPart(
                text=(
                    "To calculate 27 \\u00d7 43:\\n\\n    27\\n  \\u00d7 43\\n"
                    "  ----\\n    81  (3 \\u00d7 27)\\n   840"
                    "  (40 \\u00d7 27)\\n"
                    "  ----\\n  1161\\n\\nTherefore, 27 \\u00d7 43 = 1,161"
                ),
                uid=None,
                type="text",
            ),
        ],
        refusal=None,
        role="assistant",
    ),
    finish_reason="stop",
    usage=CompletionUsage(
        model_name="claude-3-7-sonnet-20250219",
        prompt_tokens=44,
        completion_tokens=219,
        total_tokens=263,
        cached_used_tokens=None,
        cached_created_tokens=None,
        extra_fields=None,
        usage_was_never_given=False,
        always_override_previous_usage=False,
    ),
    uid="msg_01B",
    structured_output=None,
    output_schema_was_converted_to_item_object=False,
)

mock_response_thinking_redacted = AIResponse(
    prompt=AIPrompt(user="test"),
    message_received=AssistantAIMessage(
        content=[
            AssistantAIMessageContentReasoningPart(
                reasoning="redacted_id_0",
                uid=None,
                is_redacted=True,
                model_name="claude-3-7-sonnet-20250219",
                type="reasoning",
                index=0,
            ),
            AssistantAIMessageContentReasoningPart(
                reasoning="redacted_id_1",
                uid=None,
                is_redacted=True,
                model_name="claude-3-7-sonnet-20250219",
                type="reasoning",
                index=1,
            ),
            AssistantAIMessageContentTextPart(
                text=(
                    "I notice you've sent what appears to be some kind of "
                    "command or trigger string. However, I don't have any "
                    "special functions that respond to such commands. \\n\\nIf "
                    "you have a question or need assistance with something, "
                    "I'd be happy to help in a normal conversation. What would "
                    "you like to discuss today?"
                ),
                uid=None,
                type="text",
            ),
        ],
        refusal=None,
        role="assistant",
    ),
    finish_reason="stop",
    usage=CompletionUsage(
        model_name="claude-3-7-sonnet-20250219",
        prompt_tokens=92,
        completion_tokens=410,
        total_tokens=502,
        cached_used_tokens=None,
        cached_created_tokens=None,
        extra_fields=None,
        usage_was_never_given=False,
        always_override_previous_usage=False,
    ),
    uid="msg_01P",
    structured_output=None,
    output_schema_was_converted_to_item_object=False,
)
