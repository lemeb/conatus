# AI messages

!!! note "You might be looking for..."
    * If you're looking for information on the [`AIPrompt`
      ][conatus.models.inputs_outputs.prompt.AIPrompt] and [`AIResponse`
      ][conatus.models.inputs_outputs.response.AIResponse] classes, see
      [AI inputs and outputs: an overview](./aiprompt_airesponse.md).
    * If you're looking for information on content parts, see
      [Content parts](./content_parts.md).
    * If you're looking for information on the tool call data structures, see
      [Tool calls](./tool_calls.md).
    * If you're looking for information on data structures for streaming
      (also known as "incompletes"), see [Streaming and Incompletes](./incompletes.md).


This section describes the main classes for AI messages:

- [`AIMessage`][conatus.models.inputs_outputs.messages.AIMessage], which is a [`Union`
][typing.Union] of:
  - [`UserAIMessage`][conatus.models.inputs_outputs.messages.UserAIMessage], a message from
    the user
  - [`SystemAIMessage`][conatus.models.inputs_outputs.messages.SystemAIMessage], a message
    from the system
  - [`DeveloperAIMessage`][conatus.models.inputs_outputs.messages.DeveloperAIMessage], a
    message from the developer (or system)
  - [`AssistantAIMessage`][conatus.models.inputs_outputs.messages.AssistantAIMessage], a message
    from the assistant
  - [`ToolResponseAIMessage`][conatus.models.inputs_outputs.messages.ToolResponseAIMessage],
    a message that incorporates a response from a tool call.

## Visual explanation

This visualization should help you understand the class hierarchy of the
messages:

[![Message class hierarchy](../../NarrativeSlides/NarrativeSlides.037.jpeg)](../../NarrativeSlides/NarrativeSlides.037.jpeg)

## Message categories

!!! note
    To make this section more readable, we're not showing the full
    path of the classes, but they can also be imported from the
    `conatus.models.inputs_outputs.messages` module.

::: conatus.models.inputs_outputs.messages.AIMessage
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.messages.UserAIMessage
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.messages.AssistantAIMessage
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.messages.ToolResponseAIMessage
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.messages.SystemAIMessage
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.messages.DeveloperAIMessage
    options:
        show_root_full_path: false

## Completion usage

::: conatus.models.inputs_outputs.usage.CompletionUsage
    options:
        show_root_full_path: false
