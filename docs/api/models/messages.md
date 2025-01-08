# AI Message data structures

## Introduction

The specification of our [`AI models`][conatus.models.base.BaseAIModel] classes
relies on two classes defined here:

- [`AIPrompt`][conatus.models.messages.AIPrompt], which is what the user
  provides to the AI model.
- [`AIResponse`][conatus.models.messages.AIResponse], which is what the AI
  model returns to the user.

### If you want to customize the AI prompt

To faciliate the creation of AI prompts, we provide a class method
[`AIPrompt.easy_init`][conatus.models.messages.AIPrompt.easy_init] that
takes a user prompt, an optional developer prompt, and an optional list of
actions, and converts all of this to a valid [`AIPrompt`
][conatus.models.messages.AIPrompt].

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

### Visual explanation

This visualisation should help you understand the class hierarchy of the
messages:

[![Message class hierarachy](../../NarrativeSlides/NarrativeSlides.037.jpeg)
](../../NarrativeSlides/NarrativeSlides.037.jpeg)

## Main classes

::: conatus.models.messages.AIPrompt
::: conatus.models.messages.AIResponse
::: conatus.models.messages.FinishReasons

## Message categories

::: conatus.models.messages.AIMessage
::: conatus.models.messages.UserAIMessage
::: conatus.models.messages.AssistantAIMessage
::: conatus.models.messages.ToolResponseAIMessage
::: conatus.models.messages.SystemAIMessage
::: conatus.models.messages.DeveloperAIMessage

## Content parts for UserAIMessage

::: conatus.models.messages.UserAIMessageContentPart
::: conatus.models.messages.UserAIMessageContentTextPart
::: conatus.models.messages.UserAIMessageContentImagePart

## Content parts for `AssistantAIMessage`

::: conatus.models.messages.AssistantAIMessageContentPart
::: conatus.models.messages.AssistantAIMessageContentTextPart
::: conatus.models.messages.AssistantAIMessageContentToolCallPart
::: conatus.models.messages.AssistantAIMessageContentRefusalPart

## Tool specification

::: conatus.models.messages.AIToolSpecification
::: conatus.models.messages.AIToolCall
