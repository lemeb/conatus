# Base AI Model

!!! warning "For developers only"
    This page is addressed to developers who want to extend the [`BaseAIModel`
    ][conatus.models.base.BaseAIModel] class.

    End users should use classes such as [`OpenAIModel`
    ][conatus.models.open_ai.OpenAIModel].

!!! info "More information in the 'How-to' section"

    We also have a [How-to section on adding a new AI provider
    ](../../how_tos/add_ai_provider.md), which provides a step-by-step guide
    on how to add a new AI provider to Conatus.

The [`BaseAIModel`][conatus.models.base.BaseAIModel] class is an abstract
class that defines the interface for all AI models. It is meant to be
a wrapper around an AI model's client and its call function.

!!! note
    Here, "call function" means the method, generally provided by the AI
    provider's SDK, that generates a response from a prompt. The actual name
    of that function might vary from provider to provider ("create",
    "generate", etc.)

## One instantiation per model configuration

There should be one instantiation of the class **per model
configuration**. In multi-agent scenarios, you might have multiple
instantiations of the class, but each one should be for a different model
configuration.

Therefore, you should design your classes so that instantiating a new model
with a given configuration is really quick. For example, it's probably a bad
idea to create a new client for every instance of the class, since it
generally entails some network calls.

We provide the convenience method [`with_config`
][conatus.models.base.BaseAIModel.with_config] to help you create a new
instance of the class with a given configuration, so that you don't have to
set up the client again. Once again, this should be useful in multi-agent
system.

## Initialization

The `__init__` method is already implemented, and offers a few features:

* It calls [`ModelConfig.apply_config`
    ][conatus.models.config.ModelConfig.apply_config], which automatically
    reconciles the configuration passed by the user with the default
    configuration (see below), which is obtained by calling the
    [`default_config`][conatus.models.base.BaseAIModel.default_config] method.

* It initializes the client, either by using the client passed by the user,
    or by calling the [`default_client`
    ][conatus.models.base.BaseAIModel.default_client] method. That method,
    which needs to be implemented by subclasses, is responsible for creating
    the client. If your subclass implements the [`api_key_env_variable`
    ][conatus.models.base.BaseAIModel.api_key_env_variable] class attribute,
    the default `__init__` method will use the [`get_api_key`
    ][conatus.models.base.BaseAIModel.get_api_key] method to retrieve the
    API key from the environment variables.

## Configuration

We expect the `config` attribute of the class to be of type [`ModelConfig`
][conatus.models.base.ModelConfig].

### Creating a custom configuration

You should create a subclass of [`ModelConfig`][conatus.models.base.ModelConfig]
to support your specific needs (e.g. adding new arguments if your AI
provider supports specific arguments in their API.) This is one of the
reasons why [`BaseAIModel`][conatus.models.base.BaseAIModel] is a generic
class; this way, you can be sure that if you add configuration arguments,
you can retrieve them within the class without issues.

For instance, [`OpenAIModelConfig`
][conatus.models.open_ai.OpenAIModelConfig] has a `timeout` argument,
which is not present in [`ModelConfig`][conatus.models.base.ModelConfig].

### Configuring an AI model from a user perspective

Here's how the user should handle configuration values:

* The configuration might be passed either at `__init__` or at the [`call`
    ][conatus.models.base.BaseAIModel.call] method. In either case, you must
    try to honor its values. If they differ, the values passed at the
    [`call`][conatus.models.base.BaseAIModel.call] method will override the
    ones passed at the `__init__` method.

* Users should be able to pass a dictionary to the [`call`
    ][conatus.models.base.BaseAIModel.call] method, and the values will be
    used to override the ones in the configuration. In fact, for the [`call`
    ][conatus.models.base.BaseAIModel.call] method, the user should generally
    pass a dictionary. If they don't do this, any keyword argument that is
    not explicitly passed will be reset to a default value, which might not
    be the intended effect.

We provide a convenience method [`ModelConfig.apply_config`
][conatus.models.config.ModelConfig.apply_config] to help you reconcile
the default configuration with the user-provided configuration.

## Passing the configuration to the AI model

One thing you want to do with [`ModelConfig`
][conatus.models.base.ModelConfig] is to pass the values directly
to the AI model through its calling method. For this, you can use the
[`to_kwargs`][conatus.models.base.ModelConfig.to_kwargs] method, which
returns a dictionary with the configuration, and can be then passed
as keyword arguments in your call method.

Nevertheless, some attributes in [`ModelConfig`
][conatus.models.base.ModelConfig] are not meant to be passed in the call
method. For instance:

* The `api_key` attribute is not meant to be passed in the call method,
    because it's meant to be set in the client.

* The [`stdout_mode`][conatus.models.base.ModelConfig.stdout_mode] attribute
    is not meant to be passed in the call method, because it's meant to be set
    in the printing mix-in.

In order to distinguish between the two, you can define a [`TypedDict`
][typing.TypedDict] that matches the arguments expected by the provider
in the call method, and then use it as the specification in the
[`to_kwargs`][conatus.models.base.ModelConfig.to_kwargs] method.

One example of this is [`OpenAIModelCCSpec`
][conatus.models.open_ai.OpenAIModelCCSpec], which ensures that only
the arguments expected by the OpenAI API are passed in the call method.

## Mocks

You can set the `use_mock` attribute to `True` to use a mock client. We
try always to set it to `True` during testing. One mechanism to do this is
to set the `ALWAYS_USE_MOCK` environment variable to `True`. You should
try to honor this.

## The `call` methods

Any subclass needs to implement four methods that wrap around the underlying
call function of the AI model. These are:

* [`call`][conatus.models.base.BaseAIModel.call], for synchronous calls
* [`acall`][conatus.models.base.BaseAIModel.acall], for asynchronous calls
* [`call_stream`][conatus.models.base.BaseAIModel.call_stream], for
    synchronous streaming calls
* [`acall_stream`][conatus.models.base.BaseAIModel.acall_stream], for
    asynchronous streaming calls

All of these functions need to return an [`AIResponse`
][conatus.models.inputs_outputs.response.AIResponse] object.

The [`simple_call`][conatus.models.base.BaseAIModel.simple_call] method is
a convenience method for the [`call`][conatus.models.base.BaseAIModel.call]
method.

## Converting messages and tools to the AI model format

The [`BaseAIModel`][conatus.models.base.BaseAIModel] class provides two
methods to convert the messages and tools to the AI model format:

* [`convert_messages_to_ai_model_format`
][conatus.models.base.BaseAIModel.convert_messages_to_ai_model_format]
* [`convert_tools_to_ai_model_format`
][conatus.models.base.BaseAIModel.convert_tools_to_ai_model_format]

These methods are meant to be overridden by subclasses.

In turn, these methods are leveraged by the [`prepare_call_args`
][conatus.models.base.BaseAIModel.prepare_call_args] method. This method
can be used as is, as long as you override the methods above.

::: conatus.models.base.BaseAIModel

## Type utilities

These are type utilities that are used in the [`BaseAIModel`
][conatus.models.base.BaseAIModel]. They are useful to understand when
implementing a subclass.

::: conatus.models.base.ClientType
::: conatus.models.base.MessageType
::: conatus.models.base.ToolType
