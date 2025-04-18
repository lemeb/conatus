## Introduction

The [`OpenAIModel`][conatus.models.open_ai.OpenAIModel] class is a wrapper
around the OpenAI API. It implements the [`BaseAIModel`][conatus.models.base.BaseAIModel]
interface.

## Chat Completions API vs Responses API

The OpenAI API has two different ways to interact with the model [^assistant]:

1. The [Chat Completions API](https://platform.openai.com/docs/api-reference/chat/create)
, introduced in 2022
2. The [Responses API](https://platform.openai.com/docs/api-reference/responses/create)
, introduced in 2024

By default, [`OpenAIModel`][conatus.models.open_ai.OpenAIModel] uses the
Responses API, but we support the Chat Completions API as well. You can
choose to use the Chat Completions API by setting the
`uses_chat_completion_api` parameter to `True` when initializing the model.

Note that some features are not supported by the Chat Completions API, such as
computer use.

[^assistant]: No, the Assistants API does not count 😇.

### Examples

!!! warning "Don't forget the API key!"
    For the following examples to work, you need to set the `OPENAI_API_KEY`
    environment variable. We also support `.env` files, so you can use that
    instead of the environment variable. You can also pass the API key as an
    argument to the constructor.

#### Simple call

```python
from conatus.models import OpenAIModel

model = OpenAIModel()
q = "Which US state has never recorded temperatures below 0°F?"
response = model.simple_call(q)
# > That would be Hawaii.
```

#### Call with actions

```python
from conatus import action, AIPrompt
from conatus.models import OpenAIModel

@action
def multiply_two_numbers(a: int, b: int) -> int:
    return a * b

model = OpenAIModel()
prompt = AIPrompt(
    user="What is 2219 times 8393?",
    actions=[multiply_two_numbers],
)
response = model.call(prompt)
# > AIResponse(...)
```

#### Switch between models

```python
from conatus.models import OpenAIModel

model = OpenAIModel(model_name="gpt-4o-mini")
response = model.simple_call("What is 2219 times 8393?")
# > 18 624 067

model = OpenAIModel(model_name="o3-mini")
response = model.simple_call("What is 2219 times 8393?")
# > 18 624 067

model = OpenAIModel(model_type="reasoning")
assert model.model_config.model_name == "o3"
response = model.simple_call("What is 2219 times 8393?")
# > 18 624 067
```

### Configuration

You can configure the model using the `model_config` argument either at
initialization or later on:

```python
from conatus.models import OpenAIModel
from conatus.models.open_ai import OpenAIModelConfig

# This works
model = OpenAIModel(model_config={"temperature": 0.5})
assert model.model_config.temperature == 0.5

# This is essentially equivalent
model = OpenAIModel(model_config=OpenAIModelConfig(temperature=0.7))
assert model.model_config.temperature == 0.7

# You can also define the configuration as you call the model
# We recommend passing a dictionary here, so that users don't unintentionally
# re-establish default values.
response = model.simple_call(
    "What is the world's oldest newspaper still in circulation?",
    model_config={"temperature": 0.9},
)
# > The world's oldest newspaper still in circulation is the public
# > record from the government of Sweden.
```

<!-- markdownlint-disable MD046 -->

!!! info "Message conversion methods are omitted on this page"

    The [`OpenAIModel`][conatus.models.open_ai.OpenAIModel] class contains
    a number of private methods related to the conversion of messages from
    their OpenAI specification to [`AIMessage`
    ][conatus.models.inputs_outputs.messages.AIMessage] objects, and vice-versa.

    These methods are not documented on this website, but you can look at
    the source code if you're curious. This might be of particular interest
    if you want to implement your own [`BaseAIModel`
    ][conatus.models.base.BaseAIModel] subclass.

    For more information on how to implement your own model, see the
    [**"How-to: Add a new AI provider"**](../../how_tos/add_ai_provider.md)

## Model

::: conatus.models.open_ai.open_ai.OpenAIModel

## Configuration class

There are three relevant classes for the configuration of the OpenAI model:

- [`OpenAIModelConfig`][conatus.models.open_ai.open_ai.OpenAIModelConfig], which
  handles all the configuration values for the OpenAI model.
- [`OpenAIModelCCSpec`][conatus.models.open_ai.open_ai.OpenAIModelCCSpec], which
  handles the configuration values that are specific to the Chat Completions
  API. Note here that this is a [`TypedDict`][typing.TypedDict], because
  we need to pass them as keyword arguments to the OpenAI API.
- [`OpenAIModelResponseSpec`][conatus.models.open_ai.open_ai.OpenAIModelResponseSpec],
  which handles the configuration values that are specific to the Responses
  API. Note here that this is a [`TypedDict`][typing.TypedDict], because
  we need to pass them as keyword arguments to the OpenAI API.

::: conatus.models.open_ai.open_ai.OpenAIModelConfig
::: conatus.models.open_ai.open_ai.OpenAIModelCCSpec
::: conatus.models.open_ai.open_ai.OpenAIModelResponseSpec

### Defaults

::: conatus.models.open_ai.open_ai.DEFAULT_OPENAI_MODEL_NAME
::: conatus.models.open_ai.open_ai.DEFAULT_OPENAI_MAX_TOKENS
::: conatus.models.open_ai.open_ai.DEFAULT_OPENAI_TEMPERATURE
::: conatus.models.open_ai.open_ai.DEFAULT_OPENAI_TIMEOUT
::: conatus.models.open_ai.open_ai.DEFAULT_OPENAI_USE_MOCK

## Mocks

!!! warning "Developer only"

    The following classes are mocks (e.g. simulated responses) for the OpenAI
    model. They are not meant to be used directly, but are useful for testing.

::: conatus.models.mocks.open_ai
