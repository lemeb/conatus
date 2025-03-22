# Incomplete inputs and outputs (Streaming)
<!-- markdownlint-disable MD046 -->

!!! note "You might be looking for..."

    * If you're looking for information on the [`AIPrompt`
      ][conatus.models.inputs_outputs.prompt.AIPrompt] and [`AIResponse`
      ][conatus.models.inputs_outputs.response.AIResponse] classes, see
      [AI inputs and outputs: an overview](./aiprompt_airesponse.md).
    * If you're looking for information on the [`AIMessage`
      ][conatus.models.inputs_outputs.messages.AIMessage] classes, see
      [AI messages](./messages.md).
    * If you're looking for information on content parts, see
      [Content parts](./content_parts.md).
    * If you're looking for information on the tool call data structures, see
      [Tool calls](./tool_calls.md).

This section contains information on the data structures for streaming
(also known as "incompletes"). We have designed these data structures to be
able to add them to each other seamlessly with the `+` operator.

Please see below on how to use them.

## Visual explanation

This visualization should help you understand the class hierarchy of the
messages:

[![Message class hierarchy](../../NarrativeSlides/NarrativeSlides.037.jpeg)](../../NarrativeSlides/NarrativeSlides.037.jpeg)

You can see in this image that the classes with a "I" in front of their name
have incomplete counterparts, which you can find below.

## How it works

If you want to implement streaming responses, the most important complication
is that you need to handle incomplete messages, and you need to determine
how to add them to each other.

The following classes can help:

1. They can be instantiated without any arguments, and have generally much
   looser requirements than their 'complete' counterparts.
2. They can be added to each other with the `+` operator. The logic of how
   the addition is performed is custom to each class. They can also be added
   to a `None` object, which is useful for implementing streaming responses.
3. They have a `complete` method that converts them to their 'complete'
   counterparts.

In practice, it looks like this:

```python
from conatus.models.inputs_outputs.content_parts import (
    IncompleteAssistantAIMessageContentTextPart as IncompleteTextPart,
)

text_part = IncompleteTextPart(text="Hello")
text_part2 = IncompleteTextPart(text=" world")

assert (text_part + text_part2) == IncompleteTextPart(text="Hello world")
assert (text_part2 + text_part) == IncompleteTextPart(text=" worldHello")
assert (text_part + IncompleteTextPart()) == text_part
```

You can also make sure that the addition is "smart", in that it will merge
content parts that are continuation, but not if they are distinct content parts.

```python
from conatus.models.inputs_outputs.messages import IncompleteAssistantAIMessage
from conatus.models.inputs_outputs.content_parts import (
    IncompleteAssistantAIMessageContentToolCallPart as IncompleteToolCallPart,
)
from conatus.models.inputs_outputs.tool_calls import IncompleteAIToolCall

# We have two stream events...
tool_call_chunk_0a = IncompleteToolCallPart(
    uid="call_0", tool_call=IncompleteAIToolCall(returned_arguments='{"a": ')
)
tool_call_chunk_0b = IncompleteToolCallPart(
    uid=None, tool_call=IncompleteAIToolCall(returned_arguments='1}')
)

# That are functionally equivalent to this complete tool call:
tool_call_chunk_0_complete = IncompleteToolCallPart(
    uid="call_0", tool_call=IncompleteAIToolCall(returned_arguments='{"a": 1}')
)

# ...and this one, which is different:
tool_call_chunk_1 = IncompleteToolCallPart(
    uid="call_1", tool_call=IncompleteAIToolCall(returned_arguments='{"b": 2}')
)
chunk0a = IncompleteAssistantAIMessage(content=[tool_call_chunk_0a])
chunk0b = IncompleteAssistantAIMessage(content=[tool_call_chunk_0b])
chunk1 = IncompleteAssistantAIMessage(content=[tool_call_chunk_1])

# We can add the two chunks together to get the complete tool call:
assert (chunk0a + chunk0b) == IncompleteAssistantAIMessage(
    content=[tool_call_chunk_0_complete]
)

# But if we add a different chunk, it will not be added:
assert (chunk0a + chunk0b + chunk1) == IncompleteAssistantAIMessage(
    content=[tool_call_chunk_0_complete, tool_call_chunk_1]
)
```

## Base class for all incomplete data structures

::: conatus.models.inputs_outputs.common.T
::: conatus.models.inputs_outputs.common.Addable
    options:
        members:
            - __add__
            - __radd__
::: conatus.models.inputs_outputs.common.Incomplete
    options:
        members:
            - complete

## Incomplete data structures

::: conatus.models.inputs_outputs.response.IncompleteAIResponse
::: conatus.models.inputs_outputs.messages.IncompleteAssistantAIMessage

::: conatus.models.inputs_outputs.content_parts.IncompleteAssistantAIMessageContentPart
::: conatus.models.inputs_outputs.content_parts.IncompleteAssistantAIMessageContentTextPart
::: conatus.models.inputs_outputs.content_parts.IncompleteAssistantAIMessageContentToolCallPart
::: conatus.models.inputs_outputs.content_parts.IncompleteAssistantAIMessageContentRefusalPart
::: conatus.models.inputs_outputs.content_parts.IncompleteAssistantAIMessageContentReasoningPart

## Incomplete tool calls

::: conatus.models.inputs_outputs.tool_calls.IncompleteAIToolCall
