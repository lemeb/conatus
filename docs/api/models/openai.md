## Introduction

The [`OpenAIModel`][conatus.models.open_ai.OpenAIModel] class is a wrapper
around the OpenAI API. It implements the [`BaseAIModel`][conatus.models.base.BaseAIModel]
interface.

### Examples

!!! warning "Don't forget the API key!"
    For the following examples to work, you need to set the `OPENAI_API_KEY`
    environment variable. Otherwise, you can always pass the API key as an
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
from conatus import action
from conatus.models import OpenAIModel
from conatus.models.messages import AIPrompt

@action
def multiply_two_numbers(a: int, b: int) -> int:
    return a * b

model = OpenAIModel()
prompt = AIPrompt(
    user_prompt="What is 2219 times 8393?",
    actions=[multiply_two_numbers],
)
response = model.call(prompt)
# > AIResponse(...)
```

### Configuration

You can configure the model using the `config` argument either at
initialization or later on:

```python
from conatus.models import OpenAIModel
from conatus.models.open_ai import OpenAIModelConfig

# This works
model = OpenAIModel(config={"temperature": 0.5})
assert model.config.temperature == 0.5

# This is essentially equivalent
model = OpenAIModel(config=OpenAIModelConfig(temperature=0.7))
assert model.config.temperature == 0.7

# You can also define the configuration as you call the model
# We recommend passing a dictionary here, so that users don't unintentionally
# re-establish default values.
response = model.simple_call(
    "What is the world's oldest newspaper still in circulation?",
    config={"temperature": 0.9},
)
# > The world's oldest newspaper still in circulation is the public
# > record from the government of Sweden.
```

<!-- markdownlint-disable MD046 -->

!!! info "Message conversion methods are omitted on this page"

    The [`OpenAIModel`][conatus.models.open_ai.OpenAIModel] class contains
    a number of private methods related to the conversion of messages from
    their OpenAI specification to [`AIMessage`
    ][conatus.models.messages.AIMessage] objects, and vice-versa.

    These methods are not documented on this website, but you can look at
    the source code if you're curious. This might be of particular interest
    if you want to implement your own [`BaseAIModel`
    ][conatus.models.base.BaseAIModel] subclass.

    For more information on how to implement your own model, see the
    [**"How-to: Add a new AI provider"**](../../how_tos/add_ai_provider.md)

## Model

::: conatus.models.open_ai.open_ai.OpenAIModel

## Configuration class

::: conatus.models.open_ai.open_ai.OpenAIModelConfig
::: conatus.models.open_ai.open_ai.OpenAIModelCallFuncSpec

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
