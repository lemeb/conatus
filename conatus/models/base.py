"""Base abstract class for all AI models.

This class is meant to be a wrapper around a client for an AI model. In
general, there should one instantiation of the class **per model
configuration**.

# The [`BaseAIModel`][conatus.models.base.BaseAIModel] 'contract'

The [`BaseAIModel`][conatus.models.base.BaseAIModel] class is an abstract
class that defines the interface for all AI models.

## One instantiation per model configuration

As said before, there should be one instantiation of the class **per model
configuration**. In multi-agent scenarios, you might have multiple
instantiations of the class, but each one should be for a different model
configuration.

Therefore, you should design your classes so that instantiating a new model
with a given configuration is really quick. For example, it's probably a bad
idea to create a new client for every instance of the class.

## Configuration

XXX

The configuration might be passed either at `__init__` or at the `call` method.
In either case, you must try to honor its values. If they differ, the values
passed at the `call` method will override the ones passed at the `__init__`
method.

XXX

You can add additional arguments to the [`ModelConfig`
][conatus.models.base.ModelConfig] class to support your specific needs. This is
why [`BaseAIModel`][conatus.models.base.BaseAIModel] is a generic class; this
way, you can be sure that if you add configuration arguments, you can
retrieve them within the class without issues.
"""

import os
from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass
from typing import (
    Any,
    Generic,
    Literal,
    Self,
    TypeVar,
    cast,
    overload,
    override,
)

from conatus.models.messages import (
    AIMessage,
    AIPrompt,
    AIResponse,
    AIToolSpecification,
)
from conatus.utils.errors import OpenAIAPIKeyMissingError
from conatus.utils.logger import logger


class NotGiven:
    """A sentinel object to represent a missing argument."""

    def __bool__(self) -> Literal[False]:
        """Return False."""
        return False

    @override
    def __repr__(self) -> str:
        """Return the string representation of the sentinel object."""
        return "NOT_GIVEN"


V = TypeVar("V")

OptionalArg = V | NotGiven
"""Optional argument type.

This is a type that can be either a value or the [`NotGiven`
][conatus.models.base.NotGiven] sentinel object.
"""


CTUS_NOT_GIVEN = NotGiven()
"""Not given sentinel object, specific to our project."""

S = TypeVar("S")
"""Specification type.

This is a dictionary that matches the arguments expected by the provider.
"""


@dataclass
class ModelConfig:
    """The configuration for a given model.

    We're only showing some of the available arguments; if you need more, you
    can always add them after instantiation. Or, even better, you can subclass
    this class and add them there.


    One method that might be useful is [`to_kwargs`
    ][conatus.models.base.ModelConfig.to_kwargs], which returns a dictionary
    of the configuration. In that method, you can provide a specification,
    which is a [`TypedDict`][typing.TypedDict] that matches some of the
    arguments expected by the provider, as well as a not_given_sentinel,
    which is an object that is used to represent a missing argument. See the
    [`OpenAIModel`][conatus.models.open_ai.OpenAIModel] implementation for
    an example.
    """

    model_name: OptionalArg[str] = CTUS_NOT_GIVEN
    """The name of the model to use."""

    max_tokens: OptionalArg[int] = CTUS_NOT_GIVEN
    """The maximum number of tokens to generate."""

    stream: OptionalArg[bool] = CTUS_NOT_GIVEN
    """Whether to stream the response or not."""

    temperature: OptionalArg[float] = CTUS_NOT_GIVEN
    """The temperature for the model."""

    use_mock: bool = False
    """Whether to use a mock client or not.

    This is useful for testing purposes.
    """

    stdout_mode: Literal["normal", "preview", "silent"] = "normal"
    """The mode to use for the standard output.

    - `'normal'`: Notify the user that we're waiting for a response, and then
        that we're receiving the response.

    - `'preview'`: Preview the response with a fancy output that updates as them
        response is received. Only works if the response is a stream. If
       `preview` is set and the response is not a stream, it will default
        to `'normal'`.

    - `'silent'`: Do not print anything to the standard output.
    """

    @overload
    def to_kwargs(
        self,
        specification: None = None,
        not_given_sentinel: object = CTUS_NOT_GIVEN,
    ) -> dict[str, str | int | float | bool]: ...

    @overload
    def to_kwargs(
        self,
        specification: type[S],
        not_given_sentinel: object = CTUS_NOT_GIVEN,
    ) -> S: ...

    def to_kwargs(
        self,
        specification: type[S] | None = None,
        not_given_sentinel: object = CTUS_NOT_GIVEN,
    ) -> dict[str, str | int | float | bool] | S:
        """Return the configuration as a dictionary.

        The user can provide a specification, which is a dictionary that
        matches the arguments expected by the provider. If the user provides a
        specification, the method will return the configuration as a dictionary.

        The user can also provide a not_given_sentinel, which is an object
        that is used to represent a missing argument. If we encounter this
        sentinel object, we will not include it in the returned dictionary.

        If this confusing to you, look at the [`OpenAIModel`
        ][conatus.models.open_ai.OpenAIModel] implementation.

        This is useful for passing the configuration to the model.

        Args:
            specification: The specification to use. This should be a
                [`TypedDict`][typing.TypedDict]; if it's not, the method will
                throw a `TypeError`.
            not_given_sentinel: The sentinel object to use.

        Returns:
            The configuration as a dictionary.
        """
        keys: list[str]
        if specification is not None:
            optional_keys = getattr(specification, "__optional_keys__", None)
            required_keys = getattr(specification, "__required_keys__", None)
            if optional_keys is None or required_keys is None:
                msg = "The specification must be a TypedDict."
                raise TypeError(msg)
            keys = [
                *(cast(frozenset[str], required_keys)),
                *(cast(frozenset[str], optional_keys)),
            ]
        else:
            keys = list(self.__dict__.keys())
        return {
            k: v
            for k, v in self.__dict__.items()  # pyright: ignore[reportAny]
            if v is not not_given_sentinel and k in keys
        }

    @classmethod
    def from_dict(cls, config: dict[str, int | bool | str]) -> Self:
        """Create a new instance from a dictionary."""
        return cls(**config)  # pyright: ignore[reportArgumentType]


B = TypeVar("B", bound=ModelConfig)
"""The type variable for the model configuration."""

C = TypeVar("C")
"""The type variable for the client."""

M = TypeVar("M")
"""The type variable for the type of messages expected by the model.

For example, OpenAI's `chat.completions.create` function expects an
iterable of this type for its `messages` argument.
"""

T = TypeVar("T")
"""The type variable for the type of tools expected by the model.

For example, OpenAI's `chat.completions.create` function expects an
iterable of this type for its `tools` argument.
"""


class BaseAIModel(ABC, Generic[B, C, M, T]):
    """Base abstract class for all AI models.

    This class is a generic class that takes two type variables:

    - [`B`][conatus.models.base.B]: The type of the model configuration.
    - [`C`][conatus.models.base.C]: The type of the client.
    - [`M`][conatus.models.base.M]: The type of the messages expected by the
        model.
    - [`T`][conatus.models.base.T]: The type of the tools expected by the
        model.
    """

    config: B
    """The configuration for the AI model."""

    client: C
    """The client for the AI model."""

    api_key_env_variable: str
    """The environment variable that contains the API key."""

    def __init__(
        self,
        *,
        config: B
        | ModelConfig
        | dict[str, int | bool | str | float]
        | None = None,
        client: C | None = None,
        initialize_default_client_if_not_provided: bool = True,
        **kwargs: Any,  # pyright: ignore[reportExplicitAny, reportAny] # noqa: ANN401
    ) -> None:
        """Initialize the AI model."""
        self.config = self.reconcile_config(self.default_config(), config)
        self.config = self.reconcile_config(
            default_config=self.default_config(),
            user_provided_config=config,
        )
        if os.environ.get("ALWAYS_USE_MOCK", "false").lower() == "true":
            self.config.use_mock = True
            logger.info("Using mock client for %s", self.__class__.__name__)
        if initialize_default_client_if_not_provided:  # pragma: no cover
            self.client = client or self.default_client(
                config=self.config, **kwargs
            )

    def reconcile_config(
        self,
        default_config: B,
        user_provided_config: B
        | ModelConfig
        | dict[str, int | bool | str | float]
        | None,
    ) -> B:
        """Reconcile the default configuration with the provided configuration.

        Args:
            default_config: The default configuration.
            user_provided_config: The user-provided configuration, which can
                be a [`ModelConfig`][conatus.models.base.ModelConfig] object
                or a dictionary.

        Returns:
            The reconciled configuration.
        """
        _ = self
        if user_provided_config is None:
            return default_config
        user_provided_config_as_dict = (
            user_provided_config.to_kwargs()
            if isinstance(user_provided_config, ModelConfig)
            else user_provided_config
        )
        for key, value in user_provided_config_as_dict.items():
            setattr(default_config, key, value)
        return default_config

    @abstractmethod
    def convert_messages_to_ai_model_format(
        self, messages: Iterable[AIMessage]
    ) -> Iterable[M]:  # pragma: no cover
        """Convert the messages to the AI model format.

        This method is meant to be overridden by subclasses.

        Args:
            messages: The messages to convert.

        Returns:
            The converted messages.
        """
        _ = (self, messages)
        raise NotImplementedError

    @abstractmethod
    def convert_tools_to_ai_model_format(
        self, tools: Iterable[AIToolSpecification] | None
    ) -> Iterable[T] | None:  # pragma: no cover
        """Convert the tools to the AI model format.

        This method is meant to be overridden by subclasses.

        Args:
            tools: The tools to convert.

        Returns:
            The converted tools.
        """
        _ = (self, tools)
        raise NotImplementedError

    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: B
        | ModelConfig
        | dict[str, int | bool | str | float]
        | None = None,
    ) -> tuple[
        B,
        Iterable[M],
        Iterable[T] | None,
    ]:
        """Prepare the arguments for the call to the AI model.

        This method can be used as is, as long as you override the methods
        [`convert_messages_to_ai_model_format`
        ][conatus.models.base.BaseAIModel.convert_messages_to_ai_model_format]
        and [`convert_tools_to_ai_model_format`
        ][conatus.models.base.BaseAIModel.convert_tools_to_ai_model_format].

        If the user provides a dictionary, we ensure that the values of
        [`self.config`][conatus.models.base.BaseAIModel.config] are always
        honored, and that only the values provided by the user are used.

        Args:
            prompt: The prompt to send to the AI model.
            user_provided_config: The configuration for the AI model.

        Returns:
            The configuration, messages, and tools.
        """
        if isinstance(user_provided_config, dict):
            user_provided_config = type(self.config).from_dict(
                self.config.__dict__ | user_provided_config
            )
        config = self.reconcile_config(self.config, user_provided_config)
        messages = self.convert_messages_to_ai_model_format(prompt.messages)
        tools = self.convert_tools_to_ai_model_format(prompt.tools)
        return config, messages, tools

    @abstractmethod
    def call(
        self,
        prompt: AIPrompt,
        config: B
        | ModelConfig
        | dict[str, int | bool | str | float]
        | None = None,
        **kwargs: Any,  # pyright: ignore[reportExplicitAny, reportAny] # noqa: ANN401
    ) -> AIResponse:
        """Standardized call to the AI model.

        The input is a [`AIPrompt`][conatus.models.messages.AIPrompt] object,
        and the output is a [`AIResponse`][conatus.models.messages.AIResponse]
        object. We use these standardized inputs and outputs to make it easier
        to swap between AI models.

        If you want to implement this method, you should read carefully the
        [`AIPrompt`][conatus.models.messages.AIPrompt] and
        [`AIResponse`][conatus.models.messages.AIResponse] classes, because
        you will have to create the mapping between the custom data structures
        of the AI provider to the standardized data structures.

        Args:
            prompt: The prompt to send to the AI model.
            config: The configuration for the AI model.
            **kwargs: Additional keyword arguments.

        Returns:
            The response from the AI model.
        """
        raise NotImplementedError  # pragma: no cover

    def default_config(self) -> B:  # pragma: no cover
        """Return the default configuration for the model.

        This method is meant to be overridden by subclasses, but it is not
        mandatory; this is just a useful function for `__init__`.

        This is also an alternative to hard-coding the configuration in the
        class definition, which is generally frowned upon because a dictionary
        is a mutable object.
        """
        _ = self
        return cast("B", ModelConfig())

    def default_client(self, config: B, **kwargs: Any) -> C:  # noqa: ANN401  # pyright: ignore[reportUnusedParameter, reportExplicitAny, reportAny]
        """Return the default client for the model.

        This is a convenience method for `__init__`.

        Args:
            config: The configuration for the model.
            **kwargs: Additional keyword arguments.

        Returns:
            The default client for the model.
        """
        raise NotImplementedError  # pragma: no cover

    def with_config(self, config: B) -> Self:
        """Return a new instance of the model with the given configuration.

        This is useful for quickly creating a new model without having to
        instantiate a new client.

        Args:
            config: The configuration to use for the new model.

        Returns:
            A new instance of the model with the given configuration.
        """
        return self.__class__(config=config, client=self.client)

    def get_api_key(self) -> str:
        """Get the API key for the model.

        This function should be implemented to retrieve environment variables.

        Returns:
            The API key.

        Raises:
            OpenAIAPIKeyMissingError: If the API key is not found in the
                environment variables.
            ValueError: If the API key is not set in the class attribute.
        """
        if getattr(self, "api_key_env_variable", None) is None:
            msg = (
                "You need to set the `api_key_env_variable` class attribute "
                "in the subclass.\n"
            )
            raise ValueError(msg)
        if self.api_key_env_variable not in os.environ:
            msg = (
                f"You need to set the {self.api_key_env_variable} "
                "environment variable.\n"
            )
            raise OpenAIAPIKeyMissingError(msg)

        return os.environ[self.api_key_env_variable]
