# Content parts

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
    * If you're looking for information on data structures for streaming
      (also known as "incompletes"), see [Streaming and Incompletes](./incompletes.md).

## Visual explanation

This visualization should help you understand the class hierarchy of the
messages:

[![Message class hierarchy](../../NarrativeSlides/NarrativeSlides.037.jpeg)](../../NarrativeSlides/NarrativeSlides.037.jpeg)

## Content parts for [`UserAIMessage`][conatus.models.inputs_outputs.messages.UserAIMessage]

!!! note
    To make this section more readable, we're not showing the full
    path of the classes, but they can also be imported from the
    `conatus.models.messages` module.

::: conatus.models.inputs_outputs.content_parts.UserAIMessageContentPart
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.content_parts.UserAIMessageContentTextPart
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.content_parts.UserAIMessageContentImagePart
    options:
        show_root_full_path: false

## Content parts for [`AssistantAIMessage`][conatus.models.inputs_outputs.messages.AssistantAIMessage]

!!! note
    To make this section more readable, we're not showing the full
    path of the classes, but they can also be imported from the
    `conatus.models.messages` module.

::: conatus.models.inputs_outputs.content_parts.AssistantAIMessageContentPart
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.content_parts.AssistantAIMessageContentTextPart
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.content_parts.AssistantAIMessageContentToolCallPart
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.content_parts.AssistantAIMessageContentRefusalPart
    options:
        show_root_full_path: false
::: conatus.models.inputs_outputs.content_parts.AssistantAIMessageContentReasoningPart
    options:
        show_root_full_path: false
