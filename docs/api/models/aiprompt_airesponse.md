# AI inputs and outputs: An overview

!!! note "You might be looking for..."
    * If you're looking for information on the different types of [`AIMessage`
      ][conatus.models.inputs_outputs.messages.AIMessage] objects, see [AI messages](./messages.md).


## Introduction

The specification of our [`AI models`][conatus.models.base.BaseAIModel] classes
relies on two classes defined here:

* [`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt], which is what the user
  provides to the AI model. The prompt generally consists of:
  * [`messages`][conatus.models.inputs_outputs.prompt.AIPrompt.messages], which is a list
    of [`AIMessage`][conatus.models.inputs_outputs.messages.AIMessage] objects. (For more
    information, see [AI messages](./messages.md).)
  * [`tools`][conatus.models.inputs_outputs.prompt.AIPrompt.tools], which is a list
    of [`AIToolSpecification`][conatus.models.inputs_outputs.prompt.AIToolSpecification]
    objects.
* [`AIResponse`][conatus.models.inputs_outputs.response.AIResponse], which is what the AI
  model returns to the user.

### If you want to customize the AI prompt

If you want to create a custom AI prompt, you can use the [`AIPrompt`
][conatus.models.inputs_outputs.prompt.AIPrompt] constructor as follows:

```python
from conatus import action, AIPrompt
from conatus.models.inputs_outputs.messages import UserAIMessage

@action
def simple_calculator(a: int, b: int) -> int:
    return a + b

prompt = AIPrompt(
    user_prompt="What is the sum of 2222 and 3828?",
    developer_prompt="Use the tools if necessary",
    actions=[simple_calculator],
)
```

But [`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt] is more flexible than that,
and as long as you can manipulate the instances of [`AIMessage`
][conatus.models.inputs_outputs.messages.AIMessage], you do things such as:

- controlling the conversation history
- modifying the tool response message
- etc.

You can also have fun with [`AIResponse`][conatus.models.inputs_outputs.response.AIResponse],
in the sense that you can implement parsers that convert the AI response to a
more usable format.

### If you want to integrate specific AI models

New AI models will have to implement mapping functions that convert the
[`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt] to the specific AI model's
format, and the [`AIResponse`][conatus.models.inputs_outputs.response.AIResponse] to the
specific AI model's format.

That work, unfortunately, is somewhat tedious. You can look at the
[`OpenAIModel`][conatus.models.open_ai.OpenAIModel] implementation for an
example.

One category of classes you might want to rely on are the 'incomplete'
messages. These are messages (mostly counterparts to [`AssistantAIMessage`
][conatus.models.inputs_outputs.messages.AssistantAIMessage] and its components) that are not
yet complete, but can be added to each other seamlessly with the `+` operator.
(See [AI messages](./messages.md#incomplete-messages) for more information.)

### Visual explanation

This visualization should help you understand the class hierarchy of the
messages:

[![Message class hierarchy](../../NarrativeSlides/NarrativeSlides.037.jpeg)](../../NarrativeSlides/NarrativeSlides.037.jpeg)

## Main classes

::: conatus.models.inputs_outputs.prompt.AIPrompt
::: conatus.models.inputs_outputs.prompt.AIToolSpecification
::: conatus.models.inputs_outputs.response.AIResponse
::: conatus.models.inputs_outputs.response.FinishReasons
