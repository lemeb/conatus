# AI Message data structures

## Introduction

The specification of our [`AI models`][conatus.models.base.BaseAIModel] classes
relies on two classes defined here:

- [`AIPrompt`][conatus.models.messages.AIPrompt], which is what the user
  provides to the AI model.
- [`AIResponse`][conatus.models.messages.AIResponse], which is what the AI
  model returns to the user.

### If you want to customize the AI prompt

If you want to create a custom AI prompt, you can use the [`AIPrompt`
][conatus.models.messages.AIPrompt] constructor as follows:

```python
from conatus import action
from conatus.models.messages import AIPrompt, UserAIMessage

@action
def simple_calculator(a: int, b: int) -> int:
    return a + b

prompt = AIPrompt(
    user_prompt="What is the sum of 2222 and 3828?",
    developer_prompt="Use the tools if necessary",
    actions=[simple_calculator],
)
```

But [`AIPrompt`][conatus.models.messages.AIPrompt] is more flexible than that,
and as long as you can manipulate the instances of [`AIMessage`
][conatus.models.messages.AIMessage], you do things such as:

- controlling the conversation history
- modifying the tool response message
- etc.

You can also have fun with [`AIResponse`][conatus.models.messages.AIResponse],
in the sense that you can implement parsers that convert the AI response to a
more usable format.

### If you want to integrate specific AI models

New AI models will have to implement mapping functions that convert the
[`AIPrompt`][conatus.models.messages.AIPrompt] to the specific AI model's
format, and the [`AIResponse`][conatus.models.messages.AIResponse] to the
specific AI model's format.

That work, unfortunately, is somewhat tedious. You can look at the
[`OpenAIModel`][conatus.models.open_ai.OpenAIModel] implementation for an
example.

One category of classes you might want to rely on are the 'incomplete'
messages. These are messages (mostly counterparts to [`AssistantAIMessage`
][conatus.models.messages.AssistantAIMessage] and its components) that are not
yet complete, but can be added to each other seamlessly with the `+` operator.
(See [below](#incomplete-messages) for more information.)

### Visual explanation

This visualization should help you understand the class hierarchy of the
messages:

[![Message class hierarchy](../../NarrativeSlides/NarrativeSlides.037.jpeg)](../../NarrativeSlides/NarrativeSlides.037.jpeg)

## Main classes

::: conatus.models.messages.AIPrompt
::: conatus.models.messages.AIResponse
::: conatus.models.messages.FinishReasons

## Message categories

!!! note
    To make this section more readable, we're not showing the full
    path of the classes, but they can also be imported from the
    `conatus.models.messages` module.

::: conatus.models.messages.AIMessage
    options:
        show_root_full_path: false
::: conatus.models.messages.UserAIMessage
    options:
        show_root_full_path: false
::: conatus.models.messages.AssistantAIMessage
    options:
        show_root_full_path: false
::: conatus.models.messages.ToolResponseAIMessage
    options:
        show_root_full_path: false
::: conatus.models.messages.SystemAIMessage
    options:
        show_root_full_path: false
::: conatus.models.messages.DeveloperAIMessage
    options:
        show_root_full_path: false

## Content parts for UserAIMessage

!!! note
    To make this section more readable, we're not showing the full
    path of the classes, but they can also be imported from the
    `conatus.models.messages` module.

::: conatus.models.messages.UserAIMessageContentPart
    options:
        show_root_full_path: false
::: conatus.models.messages.UserAIMessageContentTextPart
    options:
        show_root_full_path: false
::: conatus.models.messages.UserAIMessageContentImagePart
    options:
        show_root_full_path: false

## Content parts for `AssistantAIMessage`

!!! note
    To make this section more readable, we're not showing the full
    path of the classes, but they can also be imported from the
    `conatus.models.messages` module.

::: conatus.models.messages.AssistantAIMessageContentPart
    options:
        show_root_full_path: false
::: conatus.models.messages.AssistantAIMessageContentTextPart
    options:
        show_root_full_path: false
::: conatus.models.messages.AssistantAIMessageContentToolCallPart
    options:
        show_root_full_path: false
::: conatus.models.messages.AssistantAIMessageContentRefusalPart
    options:
        show_root_full_path: false

## Tool specification

!!! note
    To make this section more readable, we're not showing the full
    path of the classes, but they can also be imported from the
    `conatus.models.messages` module.

::: conatus.models.messages.AIToolSpecification
    options:
        show_root_full_path: false
::: conatus.models.messages.AIToolCall
    options:
        show_root_full_path: false

## Incomplete messages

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

!!! note
    To make this section more readable, we're not showing the full
    path of the classes, but they can also be imported from the
    `conatus.models.messages` module.

::: conatus.models.messages.Addable
    options:
        show_root_full_path: false
::: conatus.models.messages.IncompleteAIResponse
    options:
        show_root_full_path: false
::: conatus.models.messages.IncompleteAssistantAIMessage
    options:
        show_root_full_path: false
::: conatus.models.messages.IncompleteAssistantAIMessageContentPart
    options:
        show_root_full_path: false
::: conatus.models.messages.IncompleteAssistantAIMessageContentTextPart
    options:
        show_root_full_path: false
::: conatus.models.messages.IncompleteAssistantAIMessageContentToolCallPart
    options:
        show_root_full_path: false
::: conatus.models.messages.IncompleteAssistantAIMessageContentRefusalPart
    options:
        show_root_full_path: false
::: conatus.models.messages.IncompleteAIToolCall
    options:
        show_root_full_path: false

## Completion usage

::: conatus.models.messages.CompletionUsage
    options:
        show_root_full_path: false
