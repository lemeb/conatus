"""Base classes for all AI models."""
# pyright: reportUnusedParameter=false

from __future__ import annotations

import contextlib
import os
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, TypeAlias, overload

from dotenv import load_dotenv

from conatus.models.config import ModelConfig, ModelConfigTD
from conatus.models.inputs_outputs.prompt import AIPrompt, OutputSchemaType
from conatus.models.printing import AIModelPrintingMixin
from conatus_common._types import CTUS_NOT_GIVEN, ParamType
from conatus_common.errors import AIModelAPIKeyMissingError
from conatus_common.logger import logger

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections.abc import Callable, Iterable

    from conatus.models.inputs_outputs.messages import SystemAIMessage
    from conatus.models.inputs_outputs.response import AIResponse
    from conatus.models.names import ModelType, ProviderName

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

OutputJSONSchemaType: TypeAlias = object
"""Alias for the type of the output JSON schema expected by the model.

This can be anything, and is a convenience type alias to make the code more
readable.
"""


@dataclass
class AIModelCallArgs:
    """The arguments for the call to the AI model.

    This class exists to be subclassed by the subclasses of [`BaseAIModel`
    ][conatus.models.base.BaseAIModel].
    """

    model_config: ModelConfig
    """The configuration for the AI model."""

    system_message: MessageType | None
    """The system message for the AI model."""

    messages: Iterable[MessageType]
    """The messages for the AI model."""

    tools: Iterable[ToolType] | None
    """The tools for the AI model."""

    output_schema: OutputJSONSchemaType | None
    """The output schema for the AI model."""

    output_schema_was_converted_to_item_object: bool = False
    """Whether the output schema was converted to an object type.

    This needs to be set to indicate to [`AIResponse`
    ][conatus.models.inputs_outputs.response.AIResponse] whether it needs
    to convert the output schema back to the original type.
    """


class BaseAIModel(ABC):
    """Base abstract class for all AI models."""

    model_config: ModelConfig
    """The configuration for the AI model."""

    model_config_cls: type[ModelConfig]
    """The class of the model configuration."""

    client: ClientType
    """The client for the AI model.

    Don't be fooled by [`ClientType`][conatus.models.base.ClientType], the
    client can be of any type.
    """

    api_key_env_variable: str
    """The environment variable that contains the API key."""

    provider: ProviderName
    """The provider of the AI model."""

    ############################################################################
    # INITIALIZATION
    ############################################################################

    def __init__(
        self,
        model_config: ModelConfig | ModelConfigTD | None = None,
        client: ClientType = None,
        *,
        get_default_client_if_not_given: bool = True,
        api_key: str | None = None,
        model_name: str | None = None,
        model_type: ModelType | None = None,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI model.

        This method can be called by subclasses, but it is not mandatory.

        Args:
            model_config: The configuration for the AI model. This can be
                either a [`ModelConfig`][conatus.models.base.ModelConfig]
                object, or a dictionary. It will be reconciled with the
                default configuration, with values from the user-provided
                config taking precedence.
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
            model_type: The type of model to use. This is used to determine the
                model name only if `model_name` is not provided. If provided,
                overrides any model type in the config.
            **kwargs: Additional keyword arguments passed to default_client()
                when creating a new client.
        """
        # In case the subclass does not define a model_config_cls, we use
        # the default ModelConfig class.
        if getattr(self, "model_config_cls", None) is None:
            self.model_config_cls = ModelConfig

        self.model_config = self.default_config().apply_config(model_config)

        if model_name is not None:
            self.model_config.model_name = model_name
        elif model_type is not None:
            maybe_default_name = self.default_model_name(model_type)
            if maybe_default_name is not None:
                self.model_config.model_name = maybe_default_name.split(":")[1]
        if api_key is not None:
            self.model_config.api_key = api_key
        if (
            os.environ.get("ALWAYS_USE_MOCK", "false").lower() == "true"
            or self.model_config.use_mock
        ):
            self.model_config.use_mock = True
            logger.info("Using mock client for %s", self.__class__.__name__)
            self.client = None
            return

        if get_default_client_if_not_given:
            self.client = client or self.default_client(
                model_config=self.model_config,
                api_key=self.model_config.api_key or self.get_api_key(),
                **kwargs,
            )
        else:
            self.client = client

    ############################################################################
    # CONFIGURATION
    ############################################################################

    def with_config(
        self,
        model_config: ModelConfig | ModelConfigTD | None,
        *,
        ignore_current_config: bool = False,
        inplace: bool = False,
    ) -> Self:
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
            model_config: The configuration for the new model.
            ignore_current_config: Whether to ignore the current configuration.
                If `True`, the new configuration will replace the current
                configuration. If `False`, the new configuration will be merged
                with the current configuration.
            inplace: Whether to modify the current instance in place. If `True`,
                the current instance will be modified in place. If `False`, a
                new instance will be returned.

        Returns:
            A new instance of the model with the given configuration.
        """
        new_config = (
            self.model_config.apply_config(
                new_config=model_config,
                inplace=False,
            )
            if not ignore_current_config
            else type(self.model_config).from_dict_instance_or_none(
                model_config
            )
        )
        if inplace:
            self.model_config = new_config
            return self
        return type(self)(
            model_config=new_config,
            client=self.client,
        )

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
        return self.model_config_cls()

    @classmethod
    def default_model_name(cls, model_type: ModelType | None) -> str | None:
        """Get the default model name for the model.

        By default, this method returns `None`, which means that the model
        will use the default model name for the provider. If you want to
        customize behavior (e.g. so that the default model name is different
        for different types of models), you can override this method.

        Args:
            model_type: The type of model to use.

        Returns:
            The default model name for the model.
        """
        _ = model_type  # pragma: no cover
        return None  # pragma: no cover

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
        do_load_dotenv = (
            os.environ.get("TEST_DO_NOT_LOAD_DOTENV", "false").lower() != "true"
        )
        if do_load_dotenv and (
            "PYTEST_CURRENT_TEST" not in os.environ
        ):  # pragma: no branch
            _ = load_dotenv()  # pragma: no cover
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

    def respawn_client(self) -> None:
        """Respawn the client.

        This method is used to respawn the client. It is mostly used so that
        we can refresh the client, which might be associated with an
        incompatible event loop.
        """
        with contextlib.suppress(RuntimeError):
            del self.client
        # We only cover this part in testing
        if (
            os.environ.get("ALWAYS_USE_MOCK", "false").lower() == "true"
            or self.model_config.use_mock
        ):  # pragma: no branch
            self.model_config.use_mock = True
            logger.info("Using mock client for %s", self.__class__.__name__)
            self.client = None
            return
        self.client = self.default_client(  # pragma: no cover
            model_config=self.model_config,
            api_key=self.model_config.api_key or self.get_api_key(),
        )

    ############################################################################
    # ABSTRACT METHODS
    ############################################################################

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

    @overload
    def call(
        self,
        prompt: AIPrompt,
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse: ...

    @overload
    def call(
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]: ...

    @abstractmethod
    def call(
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]:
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
            response_log_callback: A callback for debugging purposes.
                This callback will be called with the response information (
                e.g. the response, the model name, the usage, etc.) as a JSON
                string. Unlike the streaming variant
                (`response_log_callback_stream` on `call_stream`), this is
                called once with the full response.
            **kwargs: Additional keyword arguments.

        Returns:
            The response from the AI model.
        """
        raise NotImplementedError  # pragma: no cover

    @overload
    async def acall(
        self,
        prompt: AIPrompt,
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse: ...

    @overload
    async def acall(
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]: ...

    @abstractmethod
    async def acall(
        self,
        prompt: AIPrompt[OutputSchemaType] | AIPrompt,
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType] | AIResponse:  # pragma: no cover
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
                string. Unlike the streaming variant
                (`response_log_callback_stream` on `call_stream`), this is
                called once with the full response.
            **kwargs: Additional keyword arguments.

        Returns:
            The response from the AI model.
        """
        raise NotImplementedError

    @overload
    def call_stream(
        self,
        prompt: AIPrompt,
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse: ...

    @overload
    def call_stream(
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]: ...

    @abstractmethod
    def call_stream(
        self,
        prompt: AIPrompt[OutputSchemaType] | AIPrompt,
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType] | AIResponse:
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

    @overload
    async def acall_stream(
        self,
        prompt: AIPrompt,
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse: ...

    @overload
    async def acall_stream(
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]: ...

    @abstractmethod
    async def acall_stream(
        self,
        prompt: AIPrompt[OutputSchemaType] | AIPrompt,
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType] | AIResponse:  # pragma: no cover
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

    ############################################################################
    # HELPER METHODS
    # These methods are meant to be overridden by subclasses.
    # `prepare_call_args` can be called 'as is', but the other methods
    # should be overridden.
    ############################################################################

    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: ModelConfig | ModelConfigTD | None = None,
        *,
        computer_use_mode: bool = False,
        previous_messages_id: str | None = None,
    ) -> AIModelCallArgs:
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
            computer_use_mode: Whether to use the computer use mode.
            previous_messages_id: The ID of the last response. If `None`, we
                will not pass the `previous_messages_id` argument to the AI
                model, and we will pass both new and previous messages to the
                model. If not `None`, we will pass only the new messages to the
                model, and we will use the `previous_messages_id` to identify
                the previous messages.

        Returns:
            The call arguments. See [`AIModelCallArgs`
            ][conatus.models.base.AIModelCallArgs] for more details about the
            structure of the returned object.
        """
        model_config = self.model_config.apply_config(
            new_config=user_provided_config,
            inplace=False,
        )
        model_config.computer_use_mode = computer_use_mode
        if previous_messages_id is not None:
            model_config.only_pass_new_messages = True
            model_config.previous_messages_id = previous_messages_id
        else:
            model_config.only_pass_new_messages = False
            model_config.previous_messages_id = CTUS_NOT_GIVEN

        system_message = (
            self.convert_system_message_to_ai_model_format(
                prompt.system_message, model_config
            )
            if prompt.system_message is not None
            else None
        )
        messages = self.convert_messages_to_ai_model_format(
            prompt,
            model_config,
            only_new_messages=model_config.only_pass_new_messages,
        )
        tools = self.convert_tools_to_ai_model_format(prompt, model_config)
        output_schema, conversion_was_necessary = (
            self.convert_output_schema_to_ai_model_format(prompt, model_config)
        )
        return AIModelCallArgs(
            model_config=model_config,
            system_message=system_message,
            messages=messages,
            tools=tools,
            output_schema=output_schema,
            output_schema_was_converted_to_item_object=conversion_was_necessary,
        )

    def convert_messages_to_ai_model_format(
        self,
        prompt: AIPrompt,
        config: ModelConfig,
        *,
        only_new_messages: bool = False,
    ) -> Iterable[MessageType]:  # pragma: no cover
        """Convert the messages to the AI model format.

        This method is meant to be overridden by subclasses.

        Args:
            prompt: The prompt to convert. We pass the entire prompt in case
                processing on the prompt is needed (e.g. removing all the
                image content parts).
            config: The configuration for the AI model.
            only_new_messages: Whether to only convert the new messages. If
                `True`, we will only convert the new messages, and we will
                not include the previous messages. This should be only used
                when the `previous_messages_id` is not `None`.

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

    def convert_system_message_to_ai_model_format(
        self,
        system_message: SystemAIMessage,
        config: ModelConfig,
    ) -> MessageType:  # pragma: no cover
        """Convert the system message to the AI model format.

        This method is meant to be overridden by subclasses.

        Args:
            system_message: The system message to convert.
            config: The configuration for the AI model.

        Returns:
            The converted system message.
        """
        raise NotImplementedError

    def convert_output_schema_to_ai_model_format(
        self, prompt: AIPrompt, config: ModelConfig
    ) -> (
        tuple[OutputJSONSchemaType, bool] | tuple[None, Literal[False]]
    ):  # pragma: no cover
        """Convert the output schema to the AI model format.

        This method is meant to be overridden by subclasses.

        Args:
            prompt: The prompt to convert.
            config: The configuration for the AI model.

        Returns:
            If the AI model requires an output schema, return a tuple with the
                output schema and a boolean indicating whether the schema has
                been converted from a non-object type to an object type. This is
                sometimes necessary because the AI model requires an object type
                and the output schema is a string or a list. In this case, the
                boolean should be [`True`][True], because it will indicate
                further modifications. If there's no output schema, return
                [`None`][None] and [`False`][False].

        """
        raise NotImplementedError

    # TODO(lemeb): Create another `simple_call` API to enable streaming
    # and real-time preview
    # CTUS-59

    def simple_call(
        self,
        prompt: str,
        model_config: ModelConfig | ModelConfigTD | None = None,
        *,
        stream: bool = False,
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
            model_config: The configuration for the AI model. Passing a
                dictionary is recommended, so that users don't unintentionally
                re-establish default values.
            stream: Whether to stream the response. If `True`, the response
                will be streamed to the user. If `False`, the response will
                be returned as a string.

        Returns:
            The response from the AI model.
        """
        ai_response = (
            self.call(
                prompt=AIPrompt(prompt),
                model_config=model_config,
            )
            if not stream
            else self.call_stream(
                prompt=AIPrompt(prompt),
                model_config=model_config,
            )
        )
        return ai_response.all_text or "<empty response>"
