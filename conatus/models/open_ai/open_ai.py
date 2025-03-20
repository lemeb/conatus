"""OpenAI models."""
# pyright: reportIncompatibleVariableOverride=false

import json
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, cast, overload

from openai import NOT_GIVEN as OAI_NOT_GIVEN
from openai import AsyncOpenAI, NotGiven
from openai.types.chat import (
    ChatCompletionMessageParam,
    ChatCompletionToolParam,
)
from openai.types.responses.response_completed_event import (
    ResponseCompletedEvent,
)
from openai.types.responses.response_input_param import ResponseInputParam
from openai.types.responses.tool_param import ToolParam
from pydantic_core import PydanticSerializationError

from conatus._types import ParamType
from conatus.models._utils import recursive_dict
from conatus.models.base import BaseAIModel
from conatus.models.config import ModelConfig, ModelConfigTD
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import (
    AIResponse,
    IncompleteAIResponse,
)
from conatus.models.mocks.open_ai import (
    MockChatCompletion,
    MockResponse,
    mock_stream_cc,
    mock_stream_response,
)
from conatus.models.names import ProviderName
from conatus.models.open_ai.cc_conversion import (
    OpenAIChatCompletionConverters as OAICCConverters,
)
from conatus.models.open_ai.response_conversion import (
    OpenAIResponseConverters as OAIRConverters,
)
from conatus.models.printing import AIModelPrintingMixin
from conatus.utils.logger import logger
from conatus.utils.run_async import run_async

if sys.version_info >= (3, 12):
    from typing import TypedDict, override
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
        override,
    )

if TYPE_CHECKING:
    from openai.types import ChatModel


DEFAULT_OPENAI_MODEL_NAME = "gpt-4o"
"""The default model name.

This is not a stable API. At any given release, the default model
name may change based on OpenAI's latest model releases. If you need
to specify a model name, please do so in the `config` argument.
"""

DEFAULT_OPENAI_MAX_TOKENS = 4096
"""The default maximum number of tokens."""

DEFAULT_OPENAI_TRUNCATION = "auto"
"""The default truncation value."""

DEFAULT_OPENAI_TEMPERATURE = OAI_NOT_GIVEN
"""The default temperature value.

By default, we do not set a temperature value, and let the API figure out the
right temperature.
"""

DEFAULT_OPENAI_TIMEOUT = OAI_NOT_GIVEN
"""The default timeout value.

By default, we do not set a timeout value, and defer to the API's default.
"""

DEFAULT_OPENAI_USE_MOCK = False
"""The default use mock value."""


class OpenAIModelCCSpec(TypedDict, total=False):
    """The arguments expected by the OpenAI Chat Completions API.

    This is distinct from [`OpenAIModelConfig`
    ][conatus.models.open_ai.OpenAIModelConfig]. These arguments are only
    the ones that are passed to the OpenAI client during the call method.

    In other words, any other arguments in the [`OpenAIModelConfig`
    ][conatus.models.open_ai.OpenAIModelConfig], which can be meant for
    general configuration purposes (such as the API key), are not included
    here.
    """

    temperature: float | NotGiven
    max_tokens: int | NotGiven
    max_completion_tokens: int | NotGiven
    timeout: float | NotGiven | None


class OpenAIModelResponseSpec(TypedDict, total=False):
    """The arguments expected by the OpenAI Responses API.

    This is distinct from [`OpenAIModelConfig`
    ][conatus.models.open_ai.OpenAIModelConfig]. These arguments are only
    the ones that are passed to the OpenAI client during the call method.

    In other words, any other arguments in the [`OpenAIModelConfig`
    ][conatus.models.open_ai.OpenAIModelConfig], which can be meant for
    general configuration purposes (such as the API key), are not included
    here.

    Attributes:
        previous_response_id: The ID of the previous response. The Responses
            API allows you to use the ID of a previous response to generate a
            new response. This is useful for things like follow-ups and
            continuations.
        max_output_tokens: The maximum number of tokens to use.
        truncation: The truncation setting to use.
    """

    max_output_tokens: int | NotGiven
    truncation: Literal["auto", "disabled"] | NotGiven
    previous_response_id: str | NotGiven


@dataclass
class OpenAIModelConfig(ModelConfig):
    """The configuration for an OpenAI model, with defaults."""

    not_given_sentinel: object = OAI_NOT_GIVEN
    """The sentinel value for not given."""

    model_name: str = DEFAULT_OPENAI_MODEL_NAME
    """The name of the model to use."""

    max_tokens: int = DEFAULT_OPENAI_MAX_TOKENS
    """The maximum number of tokens to use."""

    temperature: float | NotGiven = OAI_NOT_GIVEN  # type: ignore[assignment]
    """The temperature to use."""

    use_mock: bool = DEFAULT_OPENAI_USE_MOCK
    """Whether to use a mock response.

    If so, we will use [`MockChatCompletion`
    ][conatus.models.mocks.open_ai.MockChatCompletion] objects to mock the
    response.
    """

    timeout: float | NotGiven | None = OAI_NOT_GIVEN
    """The timeout to use."""

    stdout_mode: Literal["normal", "preview", "silent"] = "normal"
    """The stdout mode to use.

    There are three different modes:
        - `'normal'`: Notify the user that we're waiting for a response,
            and then that we're receiving the response.
        - `'preview'`: Preview the response with a fancy output that
            updates as the response is received. Only works if the
            response is a stream. If `preview` is set and the response
            is not a stream, it will default to `'normal'`.
        - `'silent'`: Do not print anything to the standard output.
    """

    truncation: Literal["auto", "disabled"] = "auto"
    """The truncation to use."""

    @overload
    def get_kwargs(self, api_used: Literal["cc"]) -> OpenAIModelCCSpec: ...

    @overload
    def get_kwargs(
        self, api_used: Literal["response"]
    ) -> OpenAIModelResponseSpec: ...

    def get_kwargs(
        self, api_used: Literal["cc", "response"]
    ) -> OpenAIModelCCSpec | OpenAIModelResponseSpec:
        """Wrapper around the `to_kwargs` method.

        Args:
            api_used: The API to use.

        Returns:
            The keyword arguments.
        """
        kwargs_to_pass: OpenAIModelCCSpec | OpenAIModelResponseSpec
        if api_used == "cc":
            kwargs_to_pass = super().to_kwargs(
                specification=OpenAIModelCCSpec,
                not_given_sentinel=OAI_NOT_GIVEN,
            )
            if (
                self.model_name in {"o3-mini", "o1", "o1-mini"}
                and "max_tokens" in kwargs_to_pass
            ):
                kwargs_to_pass["max_completion_tokens"] = kwargs_to_pass[
                    "max_tokens"
                ]
                kwargs_to_pass["max_tokens"] = OAI_NOT_GIVEN
        else:
            kwargs_to_pass = super().to_kwargs(
                specification=OpenAIModelResponseSpec,
                not_given_sentinel=OAI_NOT_GIVEN,
                argument_mapping={
                    "max_tokens": "max_output_tokens",
                },
            )

        return kwargs_to_pass


@dataclass
class OpenAIModel(BaseAIModel):
    """OpenAI model."""

    model_config: OpenAIModelConfig
    """The configuration for the OpenAI model."""

    client: AsyncOpenAI
    """The OpenAI client."""

    uses_chat_completion_api: bool
    """Whether the model uses the chat completions API.

    `False` by default, meaning that the model uses the responses API.
    """

    provider: ProviderName = "openai"
    """The provider name."""

    api_key_env_variable: str = "OPENAI_API_KEY"
    """The environment variable that contains the API key."""

    _default_mock_msg: str = "hi, how are you?"

    def __init__(
        self,
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        client: AsyncOpenAI | None = None,
        *,
        get_default_client_if_not_given: bool = True,
        api_key: str | None = None,
        model_name: str | None = None,
        uses_chat_completion_api: bool = False,
    ) -> None:
        """Initialize the OpenAI model.

        Args:
            model_config: The configuration for the OpenAI model. This can be a
                [`OpenAIModelConfig`][conatus.models.open_ai.OpenAIModelConfig]
                object, a [`ModelConfig`][conatus.models.base.ModelConfig]
                object, or a dictionary.
            client: The client to use. If not provided, a new client will be
                created.
            get_default_client_if_not_given: Whether to get the default client
                if not provided.
            api_key: The API key to use. If not provided, it will be read from
                the `OPENAI_API_KEY` environment variable. If `client` is
                provided, `api_key` will be ignored.
            model_name: The name of the model to use. If not provided, it will
                be set to the default model name.
            uses_chat_completion_api: Whether the model uses the Chat
                Completions API. If not provided, it will be set to `False`.
        """
        super().__init__(
            model_config=model_config,
            client=client,
            api_key=api_key,
            model_name=model_name,
            get_default_client_if_not_given=get_default_client_if_not_given,
        )
        self.uses_chat_completion_api = uses_chat_completion_api
        logger.info(
            "Initializing OpenAI model: %s", self.model_config.model_name
        )

    @override
    def default_client(
        self,
        model_config: ModelConfig,
        api_key: str | None,
        **kwargs: ParamType,
    ) -> AsyncOpenAI:
        """Return the default client for the OpenAI model.

        Args:
            model_config: The configuration for the OpenAI model.
            api_key: The API key for the OpenAI model. Takes precedence over
                the API key in the model config.
            **kwargs: Additional arguments to pass to the OpenAI client.

        Returns:
            The OpenAI client.
        """
        api_key = api_key or model_config.api_key or self.get_api_key()
        return AsyncOpenAI(api_key="fake" if model_config.use_mock else api_key)

    @override
    def default_config(self) -> OpenAIModelConfig:
        """Return the default configuration for the model."""
        return OpenAIModelConfig()

    @override
    def call(  # type: ignore[override]
        self,
        prompt: AIPrompt,
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Call the OpenAI model using the standardized prompt and response.

        ```python
        from conatus import AIPrompt
        from conatus.models.open_ai import OpenAIModel

        model = OpenAIModel()
        prompt = AIPrompt("Hello, how are you?")
        response = model.call(prompt)
        ```

        Args:
            prompt: The prompt to send to the OpenAI model.
            model_config: The configuration to use for the OpenAI model.
                Passing a dictionary is recommended, so that users don't
                unintentionally re-establish default values.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback: A callback for debugging purposes. This
                callback will be called with the response information (
                e.g. the response, the model name, the usage, etc.) as a JSON
                string.
            **kwargs: Additional arguments to pass to the OpenAI model.

        Returns:
            The response from the OpenAI model.
        """
        return run_async(
            self.acall(
                prompt,
                model_config,
                printing_mixin_cls=printing_mixin_cls,
                prompt_log_callback=prompt_log_callback,
                response_log_callback=response_log_callback,
                **kwargs,
            )
        )

    @override
    async def acall(
        self,
        prompt: AIPrompt,
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Call the OpenAI model using the standardized prompt and response.

        For its async counterpart, see [`acall`
        ][conatus.models.open_ai.OpenAIModel.acall].

        Args:
            prompt: The prompt to send to the OpenAI model.
            model_config: The configuration to use for the OpenAI model.
                Passing a dictionary is recommended, so that users don't
                unintentionally re-establish default values.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback: A callback for debugging purposes. This
                callback will be called with the response information (
                e.g. the response, the model name, the usage, etc.) as a JSON
                string.
            printing_mixin_cls: The class to use for printing.
            **kwargs: Additional arguments to pass to the OpenAI model.

        Returns:
            The response from the OpenAI model.
        """
        if self.uses_chat_completion_api:
            return await self._acall_cc(
                prompt,
                model_config,
                printing_mixin_cls=printing_mixin_cls,
                prompt_log_callback=prompt_log_callback,
                response_log_callback=response_log_callback,
            )
        return await self._acall_response(
            prompt,
            model_config,
            printing_mixin_cls=printing_mixin_cls,
            prompt_log_callback=prompt_log_callback,
            response_log_callback=response_log_callback,
        )

    @override
    def call_stream(
        self,
        prompt: AIPrompt,
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Call the OpenAI model using the standardized prompt and response.

        For its async counterpart, see [`acall_stream`
        ][conatus.models.open_ai.OpenAIModel.acall_stream].

        Args:
            prompt: The prompt to send to the OpenAI model.
            model_config: The configuration to use for the OpenAI model.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback_stream: A callback for debugging purposes.
                This callback will be called with the response information
                (e.g. the response, the model name, the usage, etc.) as a
                JSON string. Note that this callback is called for each chunk
                of the response, and figures it out on the backend.
            printing_mixin_cls: The class to use for printing.
            **kwargs: Additional arguments to pass to the OpenAI model.

        Returns:
            The response from the OpenAI model.
        """
        return run_async(
            self.acall_stream(
                prompt,
                model_config,
                printing_mixin_cls=printing_mixin_cls,
                prompt_log_callback=prompt_log_callback,
                response_log_callback_stream=response_log_callback_stream,
                **kwargs,
            )
        )

    @override
    async def acall_stream(
        self,
        prompt: AIPrompt,
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Call the OpenAI model using the standardized prompt and response.

        For its sync counterpart, see [`call_stream`
        ][conatus.models.open_ai.OpenAIModel.call_stream].

        Args:
            prompt: The prompt to send to the OpenAI model.
            model_config: The configuration to use for the OpenAI model.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback_stream: A callback for debugging purposes.
                This callback will be called with the response information
                (e.g. the response, the model name, the usage, etc.) as a
                JSON string. Note that this callback is called for each chunk
                of the response, and figures it out on the backend.
            printing_mixin_cls: The class to use for printing.
            **kwargs: Additional arguments to pass to the OpenAI model.

        Returns:
            The response from the OpenAI model.
        """
        if self.uses_chat_completion_api:
            return await self._acall_stream_cc(
                prompt,
                model_config,
                printing_mixin_cls=printing_mixin_cls,
                prompt_log_callback=prompt_log_callback,
                response_log_callback_stream=response_log_callback_stream,
            )
        return await self._acall_stream_response(
            prompt,
            model_config,
            printing_mixin_cls=printing_mixin_cls,
            prompt_log_callback=prompt_log_callback,
            response_log_callback_stream=response_log_callback_stream,
            **kwargs,
        )

    async def _acall_cc(
        self,
        prompt: AIPrompt,
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
    ) -> AIResponse:
        """Call the OpenAI model using the Chat Completions API.

        Args:
            prompt: The prompt to send to the OpenAI model.
            model_config: The configuration to use for the OpenAI model.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback: A callback for debugging purposes. This
                callback will be called with the response information (
                e.g. the response, the model name, the usage, etc.) as a JSON
                string.

        Returns:
            The response from the OpenAI model.
        """
        model_config, messages, tools = self.prepare_call_args(
            prompt,
            model_config,
            uses_chat_completion_api=True,
        )
        printing_mixin = printing_mixin_cls(config=model_config)
        printing_mixin.print_before_sending()
        config_kwargs = model_config.get_kwargs("cc")
        if prompt_log_callback is not None:
            prompt_log_callback(
                json.dumps(
                    {
                        "messages": messages,
                        "model_name": model_config.model_name,
                        "tools": tools,
                        "config_kwargs": config_kwargs,
                    }
                )
            )
        raw_response = (
            await self.client.chat.completions.create(
                messages=messages,
                model=model_config.model_name,
                tools=tools or OAI_NOT_GIVEN,
                **config_kwargs,
            )
            if not model_config.use_mock
            else MockChatCompletion(self._default_mock_msg)
        )
        if response_log_callback is not None:
            response_log_callback(raw_response.model_dump_json())
        ai_response = OAICCConverters.openai_response_to_ai_response(
            raw_response, prompt, model_config.model_name
        )
        printing_mixin.clean_after_receiving()
        return ai_response

    async def _acall_response(
        self,
        prompt: AIPrompt,
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
    ) -> AIResponse:
        """Call the OpenAI model using the Responses API.

        Args:
            prompt: The prompt to send to the OpenAI model.
            model_config: The configuration to use for the OpenAI model.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback: A callback for debugging purposes. This
                callback will be called with the response information (
                e.g. the response, the model name, the usage, etc.) as a JSON
                string.

        Returns:
            The response from the OpenAI model.
        """
        model_config, messages, tools = self.prepare_call_args(
            prompt,
            model_config,
            uses_chat_completion_api=False,
            computer_use_mode=prompt.computer_use_config is not None,
            only_pass_new_messages=prompt.previous_response_id is not None,
            previous_response_id=prompt.previous_response_id,
        )
        printing_mixin = printing_mixin_cls(config=model_config)
        printing_mixin.print_before_sending()
        config_kwargs = model_config.get_kwargs("response")
        if prompt_log_callback is not None:
            prompt_log_callback(
                json.dumps(
                    {
                        "messages": messages,
                        "model_name": model_config.model_name,
                        "tools": tools,
                        "config_kwargs": config_kwargs,
                    }
                )
            )
        raw_response = (
            await self.client.responses.create(
                model=model_config.model_name,
                input=messages,
                tools=tools or OAI_NOT_GIVEN,
                **config_kwargs,
            )
            if not model_config.use_mock
            else MockResponse(self._default_mock_msg)
        )
        if response_log_callback is not None:
            response_log_callback(raw_response.model_dump_json())
        ai_response = OAIRConverters.openai_response_to_ai_response(
            raw_response,
            prompt,
            model_config.model_name,
            return_incomplete=False,
        )
        printing_mixin.clean_after_receiving()
        return ai_response

    async def _acall_stream_cc(
        self,
        prompt: AIPrompt,
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
    ) -> AIResponse:
        """Call the ChatCompletion API in stream mode.

        Args:
            prompt: The prompt to send to the OpenAI model.
            model_config: The configuration to use for the OpenAI model.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback_stream: A callback for debugging purposes.
                This callback will be called with the response information (
                e.g. the response, the model name, the usage, etc.) as a JSON
                string. Note that this callback is called for each chunk
                of the response, and figures it out on the backend.

        Returns:
            The response from the OpenAI model.
        """
        model_config, messages, tools = self.prepare_call_args(
            prompt, model_config, uses_chat_completion_api=True
        )
        printing_mixin = printing_mixin_cls(config=model_config)
        printing_mixin.print_before_sending()
        config_kwargs = model_config.get_kwargs("cc")
        if model_config.use_mock:  # pragma: no branch
            response_stream = await mock_stream_cc(0.001)
        # We don't cover this since this is an network API call
        else:  # pragma: no cover
            if prompt_log_callback is not None:
                prompt_log_callback(
                    json.dumps(
                        {
                            "messages": messages,
                            "model_name": model_config.model_name,
                            "tools": tools,
                            "config_kwargs": config_kwargs,
                        }
                    )
                )
            response_stream = await self.client.chat.completions.create(  # type: ignore[call-overload]
                messages=messages,
                model=cast("ChatModel | str", model_config.model_name),
                tools=cast("Iterable[ChatCompletionToolParam]", tools)
                or OAI_NOT_GIVEN,
                stream=True,
                stream_options={"include_usage": True},
                **config_kwargs,
            )
        ai_response = IncompleteAIResponse(prompt=prompt)
        async for chunk in response_stream:
            if response_log_callback_stream is not None:
                try:
                    response_as_json = chunk.model_dump_json()
                    response_log_callback_stream(response_as_json)
                except PydanticSerializationError:
                    response_as_json = str(recursive_dict(chunk))
            ai_response += OAICCConverters.openai_chunk_to_ai_response(
                chunk, prompt, model_config.model_name
            )
            printing_mixin.write_preview_response(ai_response)

        printing_mixin.clean_after_receiving()
        return ai_response.complete()

    async def _acall_stream_response(
        self,
        prompt: AIPrompt,
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
    ) -> AIResponse:
        """Call the OpenAI model using the Responses API in stream mode.

        Args:
            prompt: The prompt to send to the OpenAI model.
            model_config: The configuration to use for the OpenAI model.
            printing_mixin_cls: The class to use for printing.
            prompt_log_callback: A callback for debugging purposes. This
                callback will be called with the prompt information (
                e.g. the messages, the model name, the tools, etc.) as a JSON
                string.
            response_log_callback_stream: A callback for debugging purposes.
                This callback will be called with the response information (
                e.g. the response, the model name, the usage, etc.) as a JSON
                string. Note that this callback is called for each chunk
                of the response, and figures it out on the backend.

        Returns:
            The response from the OpenAI model.
        """
        model_config, messages, tools = self.prepare_call_args(
            prompt,
            model_config,
            uses_chat_completion_api=False,
            computer_use_mode=prompt.computer_use_config is not None,
            only_pass_new_messages=prompt.previous_response_id is not None,
            previous_response_id=prompt.previous_response_id,
        )
        printing_mixin = printing_mixin_cls(config=model_config)
        printing_mixin.print_before_sending()
        config_kwargs = model_config.get_kwargs("response")
        if model_config.use_mock:  # pragma: no branch
            response_stream = await mock_stream_response(0.001)
        else:  # pragma: no cover
            if prompt_log_callback is not None:
                prompt_log_callback(
                    json.dumps(
                        {
                            "messages": messages,
                            "model_name": model_config.model_name,
                            "tools": tools,
                            "config_kwargs": config_kwargs,
                        }
                    )
                )
            response_stream = await self.client.responses.create(
                model=model_config.model_name,
                input=messages,
                tools=tools or OAI_NOT_GIVEN,
                stream=True,
                **config_kwargs,
            )
        ai_response = IncompleteAIResponse(prompt=prompt)
        async for chunk in response_stream:
            if response_log_callback_stream is not None:
                try:
                    response_log_callback_stream(chunk.model_dump_json())
                except PydanticSerializationError:
                    response_log_callback_stream(str(recursive_dict(chunk)))
            if isinstance(chunk, ResponseCompletedEvent):
                ai_response = OAIRConverters.openai_response_to_ai_response(
                    chunk.response,
                    prompt,
                    model_config.model_name,
                    return_incomplete=True,
                )

            else:
                maybe_incomplete_ai_response = (
                    OAIRConverters.openai_chunk_to_ai_response(
                        chunk,
                        prompt,
                        model_name=model_config.model_name,
                        cu_config=prompt.computer_use_config,
                    )
                )
                if maybe_incomplete_ai_response is not None:
                    ai_response += maybe_incomplete_ai_response
            printing_mixin.write_preview_response(ai_response)

        printing_mixin.clean_after_receiving()
        if self.client:
            await self.client.close()
        self.client = self.default_client(self.model_config, self.get_api_key())
        return ai_response.complete()

    @overload  # type: ignore[override]
    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: ModelConfig | ModelConfigTD | None = None,
        *,
        uses_chat_completion_api: Literal[False],
        computer_use_mode: bool = False,
        only_pass_new_messages: bool = False,
        previous_response_id: str | None = None,
    ) -> tuple[
        OpenAIModelConfig,
        ResponseInputParam,
        Iterable[ToolParam] | None,
    ]: ...

    # Chat completion API does not support:
    # * Computer use mode
    # * Stateful capabilities
    @overload
    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: ModelConfig | ModelConfigTD | None = None,
        *,
        uses_chat_completion_api: Literal[True],
        computer_use_mode: Literal[False] = False,
        only_pass_new_messages: Literal[False] = False,
        previous_response_id: None = None,
    ) -> tuple[
        OpenAIModelConfig,
        Iterable[ChatCompletionMessageParam],
        Iterable[ChatCompletionToolParam] | None,
    ]: ...

    @override
    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: ModelConfig | ModelConfigTD | None = None,
        *,
        uses_chat_completion_api: bool = False,
        computer_use_mode: bool = False,
        only_pass_new_messages: bool = False,
        previous_response_id: str | None = None,
    ) -> (
        tuple[
            OpenAIModelConfig,
            Iterable[ChatCompletionMessageParam],
            Iterable[ChatCompletionToolParam] | None,
        ]
        | tuple[
            OpenAIModelConfig,
            ResponseInputParam,
            Iterable[ToolParam] | None,
        ]
    ):
        if uses_chat_completion_api:
            msg: str
            if computer_use_mode:
                msg = (
                    "OpenAI's chat completions API does not support computer "
                    "use mode. Please use OpenAI's Responses API instead."
                )
            elif only_pass_new_messages:
                msg = (
                    "OpenAI's chat completions API does not support only "
                    "passing new messages. Please use OpenAI's Responses API "
                    "instead."
                )
            elif previous_response_id is not None:
                msg = (
                    "OpenAI's chat completions API does not support stateful "
                    "capabilities. Please use OpenAI's Responses API instead."
                )
            else:
                return cast(
                    "tuple[OpenAIModelConfig, Iterable[ChatCompletionMessageParam], Iterable[ChatCompletionToolParam] | None]",  # noqa: E501
                    super().prepare_call_args(
                        prompt,
                        user_provided_config,
                        computer_use_mode=computer_use_mode,
                        only_pass_new_messages=only_pass_new_messages,
                        previous_response_id=previous_response_id,
                    ),
                )
            logger.error(msg)
            raise ValueError(msg)

        response_model_config, response_messages, response_tools = cast(
            "tuple[OpenAIModelConfig, ResponseInputParam, Iterable[ToolParam] | None]",  # noqa: E501
            super().prepare_call_args(
                prompt,
                user_provided_config,
                computer_use_mode=computer_use_mode,
                only_pass_new_messages=only_pass_new_messages,
                previous_response_id=previous_response_id,
            ),
        )
        if (
            computer_use_mode
            and response_model_config.model_name != "computer-use-preview"
        ):
            logger.warning(
                "The model name %s is not supported for computer use mode. "
                "Using computer-use-preview instead.",
                response_model_config.model_name,
            )
            response_model_config.model_name = "computer-use-preview"
        return response_model_config, response_messages, response_tools

    @override
    def convert_messages_to_ai_model_format(
        self,
        prompt: AIPrompt,
        config: ModelConfig,
    ) -> list[ChatCompletionMessageParam] | ResponseInputParam:
        messages = (
            prompt.messages_without_image_content_parts()
            if config.model_name in {"o1-mini", "o3-mini"}
            else prompt.messages
        )
        if self.uses_chat_completion_api:
            return OAICCConverters.ai_prompt_messages_to_openai_messages(
                messages, model_name=config.model_name or None
            )
        return OAIRConverters.ai_prompt_messages_to_openai_messages(
            messages, model_name=config.model_name or None
        )

    @override
    def convert_tools_to_ai_model_format(
        self,
        prompt: AIPrompt,
        config: ModelConfig,
    ) -> list[ChatCompletionToolParam] | list[ToolParam] | None:
        if self.uses_chat_completion_api:
            return OAICCConverters.ai_prompt_tools_to_openai_tools(prompt.tools)
        return OAIRConverters.ai_prompt_tools_to_openai_tools(prompt)
