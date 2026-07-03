# AI inputs and outputs: An overview

!!! note "You might be looking for..."
    * If you're looking for information on the different types of [`AIMessage`
      ][conatus_llm.inputs_outputs.messages.AIMessage] objects, see [AI messages](./messages.md).

## Introduction

The specification of our [`AI models`][conatus_llm.base.BaseAIModel] classes
relies on two classes defined here:

* [`AIPrompt`][conatus_llm.inputs_outputs.prompt.AIPrompt], which is what the
  user
  provides to the AI model. The prompt generally consists of:
  * [`messages`][conatus_llm.inputs_outputs.prompt.AIPrompt], which is a list
    of [`AIMessage`][conatus_llm.inputs_outputs.messages.AIMessage] objects.
    (For more
    information, see [AI messages](./messages.md).)
  * [`tools`][conatus_llm.inputs_outputs.prompt.AIPrompt], which is a list
    of [`AIToolSpecification`
    ][conatus_llm.inputs_outputs.prompt.AIToolSpecification]
    objects.
* [`AIResponse`][conatus_llm.inputs_outputs.response.AIResponse], which is
   what the AI
  model returns to the user.

### If you want to customize the AI prompt

If you want to create a custom AI prompt, you can use the [`AIPrompt`
][conatus_llm.inputs_outputs.prompt.AIPrompt] constructor as follows:

```python
from conatus import action, AIPrompt
from conatus_llm.inputs_outputs.messages import UserAIMessage

@action
def simple_calculator(a: int, b: int) -> int:
    return a + b

prompt = AIPrompt(
    user="What is the sum of 2222 and 3828?",
    system="Use the tools if necessary",
    actions=[simple_calculator],
)
```

### If you want to integrate specific AI models

New AI models will have to implement mapping functions that convert the
[`AIPrompt`][conatus_llm.inputs_outputs.prompt.AIPrompt] to the specific AI
model's format, and the [`AIResponse`
][conatus_llm.inputs_outputs.response.AIResponse] to the
specific AI model's format.

That work, unfortunately, is somewhat tedious. You can look at the
[`OpenAIModel`][conatus_llm.open_ai.OpenAIModel] implementation for an
example.

One category of classes you might want to rely on are the 'incomplete'
messages. These are messages (mostly counterparts to [`AssistantAIMessage`
][conatus_llm.inputs_outputs.messages.AssistantAIMessage] and its components)
that are not yet complete, but can be added to each other seamlessly with the
`+` operator. (See [Incomplete messages](./incompletes.md) for more
information.)

### Visual explanation

This visualization should help you understand the class hierarchy of the
messages:

[![Message class hierarchy](../../NarrativeSlides/NarrativeSlides.037.jpeg)](../../NarrativeSlides/NarrativeSlides.037.jpeg)

## Main classes

::: conatus_llm.inputs_outputs.prompt.AIPrompt
::: conatus_llm.inputs_outputs.prompt.AIToolSpecification
::: conatus_llm.inputs_outputs.response.AIResponse
::: conatus_llm.inputs_outputs.response.FinishReasons
::: conatus_llm.inputs_outputs.prompt.OutputSchemaType
