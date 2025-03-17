"""Base classes for all AI models."""
# pyright: reportUnusedParameter=false

import os
import sys
from abc import ABC, abstractmethod
from collections.abc import Callable, Iterable, Mapping
from copy import deepcopy
from typing import TypeAlias

from conatus._types import ParamType, SimpleDict
from conatus.models.config import ModelConfig
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.names import ProviderName
from conatus.models.printing import AIModelPrintingMixin
from conatus.utils.errors import AIModelAPIKeyMissingError
from conatus.utils.logger import logger

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]


ClientType: TypeAlias = ParamType
"""Alias for the type of the client.

This is a convenience type alias to make the code more readable.
"""

MessageType: TypeAlias = object
"""Alias for the type of messages expected by the model.

For example, OpenAI's `chat.completions.create` function expects an
iterable of this type for its `messages` argument.

This can be anything, and is a convenience type alias to make the code more
readable.
"""

ToolType: TypeAlias = object
"""Alias for the type of the tools expected by the model.

For example, OpenAI's `chat.completions.create` function expects an
iterable of this type for its `tools` argument.

This can be anything, and is a convenience type alias to make the code more
readable.
"""


# NOTE: For readability purposes, the documentation of `BaseAIModel` has been
# moved to the `docs/api/models/base.md` file. Please refer to that file,
# or the documentation website instead.
class BaseAIModel(ABC):
    """Base abstract class for all AI models."""

    model_config: ModelConfig
    """The configuration for the AI model."""

    client: ClientType
    """The client for the AI model.

    Don't be fooled by [`ClientType`][conatus.models.base.ClientType], the
    client can be of any type.
    """

    api_key_env_variable: str
    """The environment variable that contains the API key."""

    provider: ProviderName
    """The provider of the AI model."""

    def __init__(
        self,
        model_config: ModelConfig | SimpleDict | None = None,
        client: ClientType = None,
        *,
        get_default_client_if_not_given: bool = True,
        api_key: str | None = None,
        model_name: str | None = None,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI model.

        This method can be called by subclasses, but it is not mandatory.

        Args:
            model_config: The configuration for the AI model. This can be
                either a [`ModelConfig`][conatus.models.base.ModelConfig]
                object, or a dictionary.
            client: The client to use. If not provided, will be created using
                default_client().
            get_default_client_if_not_given: Whether to initialize
                the default client if not provided. If you want to implement
                your own client setup logic, you should always set this to
                `False`.
            api_key: The API key to use. If not provided, it will be read from
                the [`self.api_key_env_variable`
                ][conatus.models.base.BaseAIModel.api_key_env_variable]
                environment variable. Note that if you provide a client, your
                API key will be discarded.
            model_name: The name of the model to use. If provided, overrides
                any model name in the config.
            **kwargs: Additional keyword arguments passed to default_client()
                when creating a new client.
        """
        self.model_config = self.reconcile_config(
            default_config=self.default_config(),
            user_provided_config=model_config,
        )

        if model_name is not None:
            self.model_config.model_name = model_name
        if api_key is not None:
            self.model_config.api_key = api_key

        if os.environ.get("ALWAYS_USE_MOCK", "false").lower() == "true":
            self.model_config.use_mock = True
            logger.info("Using mock client for %s", self.__class__.__name__)

        if get_default_client_if_not_given:
            self.client = client or self.default_client(
                model_config=self.model_config,
                api_key=self.model_config.api_key or self.get_api_key(),
                **kwargs,
            )
        else:
            self.client = client

    # TODO(lemeb): Decide on whether to merge this with `with_config`.
    # CTUS-70
    def copy_with_new_config(
        self, model_config: ModelConfig | SimpleDict | None
    ) -> Self:
        """Return a new instance of the model with the given configuration.

        This is useful for quickly creating a new model without having to
        instantiate a new client.

        Args:
            model_config: The configuration for the new model.

        Returns:
            A new instance of the model with the given configuration.
        """
        new_instance_config: ModelConfig = self.reconcile_config(
            default_config=deepcopy(self.model_config),
            user_provided_config=model_config,
        )
        return type(self)(
            model_config=new_instance_config,
            client=self.client,
        )

    @abstractmethod
    def default_client(
        self,
        model_config: ModelConfig,
        api_key: str | None,
        **kwargs: ParamType,
    ) -> ParamType:  # pragma: no cover
        """Return the default client for the model.

        This is a convenience method used by `__init__` if the user does not
        provide a client.

        Args:
            model_config: The configuration for the model.
            api_key: The API key for the model.
            **kwargs: Additional keyword arguments.

        Returns:
            The default client for the model.
        """
        raise NotImplementedError

    @abstractmethod
    def call(
        self,
        prompt: AIPrompt,
        model_config: ModelConfig | SimpleDict | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Standardized call to the AI model.

        The input is a [`AIPrompt`
        ][conatus.models.inputs_outputs.prompt.AIPrompt] object,
        and the output is a [`AIResponse`
        ][conatus.models.inputs_outputs.response.AIResponse] object. We use
        these standardized inputs and outputs to make it easier to swap
        between AI models.

        If you want to implement this method, you should read carefully the
        [`AIPrompt`][conatus.models.inputs_outputs.prompt.AIPrompt] and
        [`AIResponse`][conatus.models.inputs_outputs.response.AIResponse]
        classes, because you will have to create the mapping between the custom
        data structures of the AI provider to the standardized data structures.

        Args:
            prompt: The prompt to send to the AI model.
            model_config: The configuration for the AI model. Passing a
                dictionary is recommended, so that users don't unintentionally
                re-establish default values.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback_stream: A callback for debugging purposes.
                This callback will be called with the response information (
                e.g. the response, the model name, the usage, etc.) as a JSON
                string. Note that this callback is called for each chunk of the
                response, and figures it out on the backend.
            **kwargs: Additional keyword arguments.

        Returns:
            The response from the AI model.
        """
        raise NotImplementedError  # pragma: no cover

    @abstractmethod
    async def acall(
        self,
        prompt: AIPrompt,
        model_config: ModelConfig | SimpleDict | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse:  # pragma: no cover
        """Call the AI model asynchronously.

        See [`call`][conatus.models.base.BaseAIModel.call] for more details.

        Args:
            prompt: The prompt to send to the AI model.
            model_config: The configuration for the AI model.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback: A callback for debugging purposes.
                This callback will be called with the response information (
                e.g. the response, the model name, the usage, etc.) as a JSON
                string.
            **kwargs: Additional keyword arguments.

        Returns:
            The response from the AI model.
        """
        raise NotImplementedError

    @abstractmethod
    def call_stream(
        self,
        prompt: AIPrompt,
        model_config: ModelConfig | SimpleDict | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Call the AI model and stream the response.

        This method is meant to be overridden by subclasses.

        Args:
            prompt: The prompt to send to the AI model.
            model_config: The configuration for the AI model.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback_stream: A callback for debugging purposes.
                This callback will be called with the response information (
                e.g. the response, the model name, the usage, etc.) as a JSON
                string. Note that this callback is called for each chunk of the
                response, and figures it out on the backend.
            **kwargs: Additional keyword arguments.

        Returns:
            The response from the AI model.
        """
        raise NotImplementedError  # pragma: no cover

    @abstractmethod
    async def acall_stream(
        self,
        prompt: AIPrompt,
        model_config: ModelConfig | SimpleDict | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse:  # pragma: no cover
        """Call the AI model and stream the response.

        This method is meant to be overridden by subclasses.

        Args:
            prompt: The prompt to send to the AI model.
            model_config: The configuration for the AI model.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback_stream: A callback for debugging purposes.
                This callback will be called with the response information (
                e.g. the response, the model name, the usage, etc.) as a JSON
                string. Note that this callback is called for each chunk of the
                response, and figures it out on the backend.
            **kwargs: Additional keyword arguments.

        Returns:
            The response from the AI model.
        """
        raise NotImplementedError  # pragma: no cover

    def reconcile_config(
        self,
        default_config: ModelConfig,
        user_provided_config: ModelConfig | SimpleDict | None,
    ) -> ModelConfig:
        """Reconcile the default configuration with the provided configuration.

        Args:
            default_config: The default configuration.
            user_provided_config: The user-provided configuration, which can
                be a [`ModelConfig`][conatus.models.base.ModelConfig] object
                or a dictionary.

        Returns:
            The reconciled configuration.
        """
        # We keep 'self' in this method to make sure that subclasses
        # can use it if needed.
        _ = self
        if user_provided_config is None:
            return default_config
        user_provided_config_as_dict = (
            user_provided_config.to_kwargs()
            if isinstance(user_provided_config, ModelConfig)
            else user_provided_config
        )
        # NOTE: Hack alert! We do this because we haven't converted
        # `ModelConfig` to a fancy TypedDict that accepts the hierarchy of
        # values yet. See CTUS-67.
        model_name = (
            user_provided_config.model_name
            if isinstance(user_provided_config, ModelConfig)
            else user_provided_config.get("model_name")
        )
        if isinstance(model_name, str):
            default_config.model_name = model_name
        for key, value in user_provided_config_as_dict.items():
            setattr(default_config, key, value)
        return default_config

    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: ModelConfig | SimpleDict | None = None,
    ) -> tuple[
        ModelConfig,
        Iterable[MessageType],
        Iterable[ToolType] | None,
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
        if isinstance(user_provided_config, Mapping):
            user_provided_config = type(self.model_config).from_dict(
                dict(self.model_config.to_kwargs()) | dict(user_provided_config)
            )
        model_config = self.reconcile_config(
            self.model_config, user_provided_config
        )
        messages = self.convert_messages_to_ai_model_format(
            prompt, model_config
        )
        tools = self.convert_tools_to_ai_model_format(prompt, model_config)
        return model_config, messages, tools

    def convert_messages_to_ai_model_format(
        self, prompt: AIPrompt, config: ModelConfig
    ) -> Iterable[MessageType]:  # pragma: no cover
        """Convert the messages to the AI model format.

        This method is meant to be overridden by subclasses.

        Args:
            prompt: The prompt to convert. We pass the entire prompt in case
                processing on the prompt is needed (e.g. removing all the
                image content parts).
            config: The configuration for the AI model.

        Returns:
            The converted messages. (Don't be fooled by the [`MessageType`
                ][conatus.models.base.MessageType] -- the messages can
                be of any type.)
        """
        raise NotImplementedError

    def convert_tools_to_ai_model_format(
        self, prompt: AIPrompt, config: ModelConfig
    ) -> Iterable[ToolType] | None:  # pragma: no cover
        """Convert the tools to the AI model format.

        This method is meant to be overridden by subclasses.

        Args:
            prompt: The prompt to convert. We pass the entire prompt in case
                processing on the tools is needed (e.g. removing certain
                incompatible tools).
            config: The configuration for the AI model.

        Returns:
            The converted tools. (Don't be fooled by the [`ToolType`
                ][conatus.models.base.ToolType] -- the tools can be of any
                type.)
        """
        raise NotImplementedError

    # TODO(lemeb): Create another `simple_call` API to enable streaming
    # and real-time preview
    # CTUS-59

    def simple_call(
        self,
        prompt: str,
        config: ModelConfig | SimpleDict | None = None,
    ) -> str:
        """Simple call to the AI model.

        This is a convenience method for the `call` method.

        ```python
        from conatus.models import OpenAIModel

        model = OpenAIModel()
        q = "Which US state has never recorded temperatures below 0°F?"
        response = model.simple_call(q)
        # > That would be Hawaii.
        ```

        Args:
            prompt: The prompt to send to the AI model.
            config: The configuration for the AI model. Passing a dictionary
                is recommended, so that users don't unintentionally re-establish
                default values.

        Returns:
            The response from the AI model.
        """
        ai_response = self.call(
            prompt=AIPrompt(prompt),
            config=config,
        )
        response_string = ""
        for content_part in ai_response.message_received.content:
            if isinstance(content_part, AssistantAIMessageContentTextPart):
                response_string += content_part.text
        return response_string

    def default_config(self) -> ModelConfig:  # pragma: no cover
        """Return the default configuration for the model.

        This method is meant to be overridden by subclasses, but it is not
        mandatory; this is just a useful function for `__init__`.

        This is also an alternative to hard-coding the configuration in the
        class definition, which is generally frowned upon because a dictionary
        is a mutable object.
        """
        # We keep 'self' in this method to make sure that subclasses
        # can use it if needed.
        _ = self
        return ModelConfig()

    def with_config(self, config: ModelConfig) -> Self:
        """Return a new instance of the model with the given configuration.

        This is useful for quickly creating a new model without having to
        instantiate a new client.

        ```python
        from conatus.models import OpenAIModel
        from conatus.models.config import ModelConfig

        model = OpenAIModel()

        model_with_config = model.with_config(ModelConfig(model_name="gpt-4o"))

        # Note that this also works if you pass a dictionary.
        model_with_config = model.with_config({"model_name": "gpt-4o"})

        assert model_with_config.config.model_name == "gpt-4o"
        assert model_with_config.client == model.client
        ```

        Args:
            config: The configuration to use for the new model.

        Returns:
            A new instance of the model with the given configuration.
        """
        return self.__class__(model_config=config, client=self.client)

    def get_api_key(self) -> str:
        """Get the API key for the model.

        This function should be implemented to retrieve environment variables.

        Returns:
            The API key.

        Raises:
            AIModelAPIKeyMissingError: If the API key is not found in the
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
            raise AIModelAPIKeyMissingError(msg)

        return os.environ[self.api_key_env_variable]

    @property
    def config(self) -> ModelConfig:
        """The configuration for the model.

        This is a convenience property for the `model_config` attribute.
        """
        return self.model_config
