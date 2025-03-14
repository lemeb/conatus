# Add a new AI provider 👍

Conatus is built to support many AI providers. For now, we support the
following:

- OpenAI, through [`OpenAIModel`][conatus.models.open_ai.OpenAIModel]

You can add support for a new AI provider by extending the common interface for
AI models, which is [`BaseAIModel`][conatus.models.base.BaseAIModel]. Note that
"AI provider" does not necessarily mean a company with an API. It can also be a
local LLM that you want to use.

This short document will guide you through the main steps of extending this base
class.

!!! info "More information in the API docs"

    This documentation is meant to be an easy overview of the steps involved in
    adding a new AI provider. For more detailed information, please refer to the
    [reference documentation](../api/models/base.md) of the
    [`BaseAIModel`][conatus.models.base.BaseAIModel] class.

!!! tip "Use [`OpenAIModel`][conatus.models.open_ai.OpenAIModel] as an example"

    [`OpenAIModel`][conatus.models.open_ai.OpenAIModel] was the first AI
    model to be added to Conatus. It is a good example of how to extend the
    base class. Don't hesitate to look at the source code of
    [`OpenAIModel`][conatus.models.open_ai.OpenAIModel] to see how it was
    implemented.

## Configuration 👍

The configuration for an AI model is stored in a [`ModelConfig`
][conatus.models.base.ModelConfig] instance.

This class is designed to be easy to use in conjunction with dictionaries:

- the user should be able to pass a dictionary to the constructor of the model,
  and the model should be able to convert that dictionary to a
  [`ModelConfig`][conatus.models.base.ModelConfig] instance. We handle this in
  the [`BaseAIModel`][conatus.models.base.BaseAIModel] class, in the
  `reconcile_config` method.

- [`ModelConfig`][conatus.models.base.ModelConfig] has a `to_kwargs` method that
  returns a dictionary with the configuration. This is useful when you deal with
  API calls that require specific arguments. (More on that below.)

If you think that your AI provider requires some configuration that is not
present in the `ModelConfig` class, you can extend the class to add your own
configuration.

You need to implement the [`default_config`
][conatus.models.base.BaseAIModel.default_config] method, so that the
constructor of your model can start with a default configuration.

### Handling missing arguments 👍

Sometimes, you want to distinguish between a missing argument and an argument
that is set to `None`.

??? question "Why would you want to do this?"

    For instance, some AI providers have a `timeout` argument that enables
    the user to control how long to wait for a response before giving up.

    So, if you have an AI provider that has a default timeout of 60 seconds,
    you could pass `timeout=30` to wait for only half that time.
    But some AI providers interpret different timeout values specially.

    In this case, if you don't pass `timeout`, the request would use the default
    value (60 seconds). But if you passed `timeout=None`, the request would
    wait indefinitely with no timeout.

To handle this, we use what is called a "not given sentinel". This is an object
that is used to represent a missing argument. This is widely used in AI
providers SDKs.

To signal that an argument is optional, but can take the value `None`, we use
the [`OptionalArg`][conatus._types.OptionalArg] type. This is a type that can be
either a value or the `NotGiven` sentinel object.

In the case of the `timeout` argument, we can define it as follows:

```python
from conatus._types import OptionalArg, CTUS_NOT_GIVEN

timeout: OptionalArg[float] = CTUS_NOT_GIVEN
```

If your AI provider has an equivalent of a "not given" sentinel, you can use it
instead of [`CTUS_NOT_GIVEN`][conatus._types.CTUS_NOT_GIVEN].

```python
from openai import NOT_GIVEN as OPENAI_NOT_GIVEN

timeout: float | type[OPENAI_NOT_GIVEN] | None = OPENAI_NOT_GIVEN
```

### Converting the configuration to a dictionary to pass to the AI provider 👍

The [`ModelConfig`][conatus.models.base.ModelConfig] class has a [
`to_kwargs`][conatus.models.base.ModelConfig.to_kwargs] method that converts the
configuration to a dictionary. This is important, since you will most likely use
a function to call the AI model that will accept options as keyword arguments.

In order to ensure that you're only passing the required arguments to the AI
provider, you will need to ensure:

1. That the arguments in the dictionary are allowed in the API call.
2. That you are only passing arguments with a value, and not the `NotGiven`
   sentinel object.

To accomplish task (1), you can provide a specification to the `to_kwargs`
method. This specification is a [`TypedDict` ][typing.TypedDict] that describes
the arguments that are allowed in the API call. You can find the OpenAI
specification in the [`OpenAIModelCCSpec`
][conatus.models.open_ai.OpenAIModelCCSpec] type (for chat completions) and the
[`OpenAIModelResponseSpec`][conatus.models.open_ai.OpenAIModelResponseSpec]
type (for the Responses API).

To accomplish task (2), you will need to provide the "not given" sentinel that
you're using in your [`ModelConfig`][conatus.models.base.ModelConfig]
implementation. This will ensure that if an argument has no value, it will not
be passed to the API call.

## Initializing the client 👍

We assume that your AI model will need a client to communicate with the AI
provider. The `__init__` method can optionally take a `client` argument. If the
user does not provide one, you will need to return a default client from the
[`default_client`][conatus.models.base.BaseAIModel.default_client] method.

This method is abstract in the [`BaseAIModel`][conatus.models.base.BaseAIModel]
class, so you will need to implement it in your subclass.

!!! question "What if I don't need a client?"

    If you don't need a client, you can just return `None` from the
    [`default_client`][conatus.models.base.BaseAIModel.default_client] method.

## Calling the AI provider 👍

You will need to implement wrappers around the AI provider's SDK.

We expect four methods to be implemented:

1. [`call`][conatus.models.base.BaseAIModel.call], which is a synchronous
   wrapper around the AI provider's SDK's generation capabilities.
2. [`acall`][conatus.models.base.BaseAIModel.acall], which is the asynchronous
   version of the `call` method.
3. [`call_stream`][conatus.models.base.BaseAIModel.call_stream], which is a
   synchronous wrapper around the AI provider's SDK's streaming capabilities.
4. [`acall_stream`][conatus.models.base.BaseAIModel.acall_stream], which is the
   asynchronous version of the `call_stream` method.

In practice, you might want to implement only the asynchronous versions of the
methods, and derive the synchronous versions from the asynchronous ones through
[`asyncio.run`][asyncio.run].

Note that these functions expect a
[`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt] instance as input, and return an
[`AIResponse`][conatus.models.inputs_outputs.response.AIResponse] instance. While you're free
to implement the logic to convert the
[`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt] instance to the AI provider's
format however you want, we recommend that you use the scaffolding defined
through the
[`prepare_call_args`][conatus.models.base.BaseAIModel.prepare_call_args] method
(see immediately below).

## Converting the prompt to the AI provider's format 👍

The [`prepare_call_args`][conatus.models.base.BaseAIModel.prepare_call_args]
method is a helper method that converts a
[`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt] instance to the AI provider's
format. It does so by calling two other helper methods:

- [`convert_messages_to_ai_model_format`
  ][conatus.models.base.BaseAIModel.convert_messages_to_ai_model_format], which
  converts the messages in the [`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt]
  instance to the AI provider's format.
- [`convert_tools_to_ai_model_format`
  ][conatus.models.base.BaseAIModel.convert_tools_to_ai_model_format], which
  converts the tools in the [`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt]
  instance to the AI provider's format.

It's probably best for you to implement these methods in your subclass. You can
look at the implementation of
[`OpenAIModel`][conatus.models.open_ai.OpenAIModel] for inspiration.

## Handling incomplete AI responses 👍

If you stream the response from the AI provider, and you want to handle the
incomplete response (e.g. by displaying it to the user), you can do so by
leveraging the [`IncompleteAIResponse`
][conatus.models.inputs_outputs.response.IncompleteAIResponse] class.

This class has a few interesting properties:

1. It can be initialized with the messages sent to the AI provider.
2. It can be added to another [`IncompleteAIResponse`
   ][conatus.models.inputs_outputs.response.IncompleteAIResponse] instance.
3. When finished, it can be converted to an [`AIResponse`
   ][conatus.models.inputs_outputs.response.AIResponse] instance through its
   [`complete`][conatus.models.inputs_outputs.response.IncompleteAIResponse.complete] method.

This means that you can do the following:

```python
from conatus import AIPrompt
from conatus.models.inputs_outputs.response import IncompleteAIResponse
from conatus.models.inputs_outputs.messages import IncompleteAssistantAIMessage

# First, you define a function that takes the chunk of the AI response
# that you receive from the AI provider, and converts it to an
# `IncompleteAIResponse` instance.
def chunk_to_incomplete_ai_response(chunk: str) -> IncompleteAIResponse: # (1)!
    return IncompleteAIResponse(
        message_received=IncompleteAssistantAIMessage(content=chunk)
    )

# Second, you initialize the `IncompleteAIResponse` instance with the messages
# sent to the AI provider.

prompt = AIPrompt("Hello, world!")
incomplete_response = IncompleteAIResponse(messages_sent=prompt.messages)

# You can now do something like this:

# response_stream = my_ai_provider.chat.completions.create(stream=True, ...)
# for chunk in response_stream:
#     incomplete_response += chunk_to_incomplete_ai_response(chunk)

# And finally, you can get the complete AI response through the
# `complete` method.
ai_response = incomplete_response.complete()
```

1. Here, the chunk is a string, but it could be a more complex object that
   contains the number of tokens, the finish reason, etc.

### Printing incomplete AI responses 👍

In practice, this is really useful to display messages to the user as they are
generated. For this, you will want to use the
[`AIModelPrintingMixin`](../api/models/printing.md) class, which handles it for
you.

You don't need to subclass this class at all. There are three methods that will
be useful to you:

- [`print_before_sending`
  ][conatus.models.base.AIModelPrintingMixin.print_before_sending], which will
  print the first message to the user (e.g. "Waiting for response from
  OpenAI...").
- [`write_preview_response`
  ][conatus.models.base.AIModelPrintingMixin.write_preview_response], which will
  be called when a new chunk of the response is received. Note that this method
  is called with the [`IncompleteAIResponse`
  ][conatus.models.inputs_outputs.response.IncompleteAIResponse] instance, so you can access
  the current state of the response.
- [`clean_after_receiving`
  ][conatus.models.base.AIModelPrintingMixin.clean_after_receiving], which will
  be called when the response is complete, and cleans up the terminal.
