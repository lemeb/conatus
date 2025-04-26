"""OpenAI models."""
# pyright: reportIncompatibleVariableOverride=false
# Fine to have private methods with many positional arguments
# ruff: noqa: PLR0917

from __future__ import annotations

import asyncio
import contextlib
import json
import sys
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, cast, overload

from openai import NOT_GIVEN as OAI_NOT_GIVEN
from openai import AsyncOpenAI, NotGiven
from openai.types.responses.response_completed_event import (
    ResponseCompletedEvent,
)
from openai.types.shared_params import Reasoning
from pydantic_core import PydanticSerializationError

from conatus.models._utils import recursive_dict
from conatus.models.base import AIModelCallArgs, BaseAIModel
from conatus.models.config import ModelConfig, ModelConfigTD
from conatus.models.inputs_outputs.response import (
    AIResponse,
    IncompleteAIResponse,
)
from conatus.models.mocks.open_ai import (
    mock_cc,
    mock_response,
    mock_stream_cc,
    mock_stream_response,
)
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
    from collections.abc import Callable, Iterable

    from openai.types import ChatModel
    from openai.types.chat import (
        ChatCompletionMessageParam,
        ChatCompletionToolParam,
    )
    from openai.types.chat.chat_completion import ChatCompletion
    from openai.types.chat.chat_completion_chunk import ChatCompletionChunk
    from openai.types.chat.chat_completion_developer_message_param import (
        ChatCompletionDeveloperMessageParam,
    )
    from openai.types.chat.chat_completion_system_message_param import (
        ChatCompletionSystemMessageParam,
    )
    from openai.types.chat.completion_create_params import ResponseFormat
    from openai.types.responses.easy_input_message_param import (
        EasyInputMessageParam,
    )
    from openai.types.responses.response import Response
    from openai.types.responses.response_input_param import ResponseInputParam
    from openai.types.responses.response_stream_event import ResponseStreamEvent
    from openai.types.responses.response_text_config_param import (
        ResponseTextConfigParam,
    )
    from openai.types.responses.tool_param import ToolParam
    from openai.types.shared_params.response_format_json_schema import (
        ResponseFormatJSONSchema,
    )
    from pydantic import TypeAdapter

    from conatus._types import AsyncFn, IteratorAsyncFn, ParamType
    from conatus.models.inputs_outputs.messages import SystemAIMessage
    from conatus.models.inputs_outputs.prompt import AIPrompt, OutputSchemaType
    from conatus.models.names import ModelName, ModelType, ProviderName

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

_REASONING_MODEL_NAMES = {
    "o4-mini",
    "o4-mini-2025-04-16",
    "o3",
    "o3-2025-04-16",
    "o3-mini",
    "o3-mini-2025-01-31",
    "o1",
    "o1-2024-12-17",
    "o1-preview",
    "o1-preview-2024-09-12",
    "o1-mini",
    "o1-mini-2024-09-12",
}

_NO_IMAGE_INPUT_MODEL_NAMES = {
    "o3-mini",
    "o3-mini-2025-01-31",
    "o1-mini",
    "o1-mini-2024-09-12",
}


@dataclass
class OpenAIModelResponseCallArgs(AIModelCallArgs):
    """The arguments for the call to the OpenAI Responses API."""

    model_config: OpenAIModelConfig
    """The configuration for the AI model."""

    system_message: EasyInputMessageParam | None
    """The system message for the AI model."""

    messages: ResponseInputParam
    """The messages for the AI model."""

    tools: Iterable[ToolParam] | None
    """The tools for the AI model."""

    output_schema: ResponseTextConfigParam | None
    """The output schema for the AI model."""

    output_schema_was_converted_to_item_object: bool = False
    """Whether the output schema was converted to an item object."""


@dataclass
class OpenAIModelCCCallArgs(AIModelCallArgs):
    """The arguments for the call to the OpenAI Chat Completions API."""

    model_config: OpenAIModelConfig
    """The configuration for the AI model."""

    system_message: (
        ChatCompletionSystemMessageParam
        | ChatCompletionDeveloperMessageParam
        | None
    )
    """The system message for the AI model."""

    messages: Iterable[ChatCompletionMessageParam]
    """The messages for the AI model."""

    tools: Iterable[ChatCompletionToolParam] | None
    """The tools for the AI model."""

    output_schema: ResponseFormat | None
    """The output schema for the AI model."""

    output_schema_was_converted_to_item_object: bool = False
    """Whether the output schema was converted to an item object."""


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
        previous_response_id: The ID of the previous response. This is used for
            stateful capabilities.
        instructions: The instructions to use. This is used to pass the
            system message to the API.
        reasoning: The reasoning parameters to use. This is used to pass the
            reasoning parameters to the API.
    """

    max_output_tokens: int | NotGiven
    truncation: Literal["auto", "disabled"] | NotGiven
    previous_response_id: str | NotGiven
    instructions: str | NotGiven
    reasoning: Reasoning | NotGiven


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

    stdout_mode: Literal["normal", "preview", "silent"] = "preview"
    """The mode to use for the standard output.

    - `'normal'`: Notify the user that we're waiting for a response, and then
        that we're receiving the response, displaying the number of chunks
        received so far.

    - `'preview'`: Preview the response with a fancy output that updates as the
        response chunks are received. Only works if the response is a stream. If
       `preview` is set and the response is not a stream, it will default
        to `'normal'`.

    - `'silent'`: Do not print anything to the standard output.

    Note that if we detect that we are running in a non TTY environment, we
    will use a special mode called `'non_tty'`, unless the user asked for
    `'silent'`.
    """

    truncation: Literal["auto", "disabled"] = "auto"
    """The truncation to use."""

    mock_stream_cc_fn: IteratorAsyncFn[ChatCompletionChunk] | None = None
    """The function to use to mock the stream.

    Note that if it passed, we will NOT call the OpenAI API.
    """

    mock_stream_response_fn: IteratorAsyncFn[ResponseStreamEvent] | None = None
    """The function to use to mock the response.

    Note that if it passed, we will NOT call the OpenAI API.
    """

    mock_cc_fn: AsyncFn[ChatCompletion] | None = None
    """The function to use to mock the response.

    Note that if it passed, we will NOT call the OpenAI API.
    """

    mock_response_fn: AsyncFn[Response] | None = None
    """The function to use to mock the response.

    Note that if it passed, we will NOT call the OpenAI API.
    """

    reasoning_effort: Literal["low", "medium", "high"] | None = None
    """The reasoning effort to use.

    Only used if the model name is a reasoning model.
    """

    reasoning_summary: Literal["auto", "concise", "detailed"] | None = None
    """The reasoning summary to use.

    Only used if the model name is a reasoning model.
    """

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
                self.model_name in _REASONING_MODEL_NAMES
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
                    "previous_messages_id": "previous_response_id",
                },
            )
            # Creating the reasoning dictionary
            reasoning_effort_not_none = self.reasoning_effort is not None
            reasoning_summary_not_none = self.reasoning_summary is not None
            if reasoning_effort_not_none or reasoning_summary_not_none:
                reasoning_dict = Reasoning()
                if reasoning_effort_not_none:
                    reasoning_dict["effort"] = self.reasoning_effort
                if reasoning_summary_not_none:
                    reasoning_dict["summary"] = self.reasoning_summary
                kwargs_to_pass["reasoning"] = reasoning_dict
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

    ############################################################################
    # INITIALIZATION
    ############################################################################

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
        model_type: ModelType | None = None,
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
            model_type: The type of model to use. This is used to determine the
                model name only if `model_name` is not provided. If provided,
                overrides any model type in the config.
            uses_chat_completion_api: Whether the model uses the Chat
                Completions API. If not provided, it will be set to `False`.
        """
        super().__init__(
            model_config=model_config,
            client=client,
            api_key=api_key,
            model_name=model_name,
            model_type=model_type,
            get_default_client_if_not_given=get_default_client_if_not_given,
        )
        self.uses_chat_completion_api = uses_chat_completion_api
        logger.info(
            "Initializing OpenAI model: %s", self.model_config.model_name
        )
        if self.model_config.use_mock:
            self._load_mock_functions()

    @classmethod
    @override
    def default_model_name(
        cls, model_type: ModelType | None
    ) -> ModelName | None:
        """Get the default model name for the OpenAI model.

        Args:
            model_type: The type of model to use.

        Returns:
            The default model name for the OpenAI model.
        """
        if model_type is None:
            return None
        match model_type:
            case "chat":
                return "openai:gpt-4.1"
            case "execution":
                return "openai:o4-mini"
            case "computer_use":
                return "openai:computer-use-preview"
            case "reasoning":
                return "openai:o3"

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

    def _load_mock_functions(self) -> None:
        """Load the mock functions."""
        self.model_config.mock_stream_cc_fn = mock_stream_cc
        self.model_config.mock_stream_response_fn = mock_stream_response
        self.model_config.mock_cc_fn = mock_cc
        self.model_config.mock_response_fn = mock_response

    def __del__(self) -> None:
        """Delete the model."""
        if getattr(self, "client", None):
            with contextlib.suppress(Exception):
                asyncio.run(self.client.close())

    ############################################################################
    # CALL INTERFACES
    ############################################################################

    @override
    def call(  # type: ignore[override]
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]:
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
        prompt: AIPrompt[OutputSchemaType],
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]:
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
        prompt: AIPrompt[OutputSchemaType],
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]:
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
        prompt: AIPrompt[OutputSchemaType],
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]:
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

    ############################################################################
    # CHAT COMPLETIONS IMPLEMENTATION
    ############################################################################

    async def _acall_cc(
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
    ) -> AIResponse[OutputSchemaType]:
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
        args, printing_mixin, config_kwargs = self._prepare_cc(
            prompt, model_config, printing_mixin_cls, prompt_log_callback
        )
        raw_response = (
            await self.client.chat.completions.create(
                messages=args.messages,
                model=args.model_config.model_name,
                tools=args.tools or OAI_NOT_GIVEN,
                response_format=args.output_schema or OAI_NOT_GIVEN,
                **config_kwargs,
            )
            if not args.model_config.mock_cc_fn
            else await args.model_config.mock_cc_fn(
                content=self._default_mock_msg
            )
        )
        if response_log_callback is not None:
            response_log_callback(raw_response.model_dump_json())
        ai_response = OAICCConverters.openai_response_to_ai_response(
            raw_response,
            prompt,
            args.model_config.model_name,
            output_schema_was_converted_to_item_object=args.output_schema_was_converted_to_item_object,
        )
        printing_mixin.clean_after_receiving()
        return ai_response

    async def _acall_stream_cc(
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
    ) -> AIResponse[OutputSchemaType]:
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
        args, printing_mixin, config_kwargs = self._prepare_cc(
            prompt, model_config, printing_mixin_cls, prompt_log_callback
        )
        if args.model_config.mock_stream_cc_fn:
            response_stream = await args.model_config.mock_stream_cc_fn()
        else:  # pragma: no cover
            response_stream = await self.client.chat.completions.create(  # type: ignore[call-overload]
                messages=args.messages,
                model=cast("ChatModel | str", args.model_config.model_name),
                tools=cast("Iterable[ChatCompletionToolParam]", args.tools)
                or OAI_NOT_GIVEN,
                stream=True,
                stream_options={"include_usage": True},
                response_format=args.output_schema or OAI_NOT_GIVEN,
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
                chunk, prompt, args.model_config.model_name
            )
            printing_mixin.write_preview_response(ai_response)

        printing_mixin.clean_after_receiving()
        return ai_response.complete(
            output_schema_was_converted_to_item_object=args.output_schema_was_converted_to_item_object,
        )

    def _prepare_cc(
        self,
        prompt: AIPrompt[Any],  # pyright: ignore[reportExplicitAny]
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
    ) -> tuple[OpenAIModelCCCallArgs, AIModelPrintingMixin, OpenAIModelCCSpec]:
        if prompt.requires_stateful_api:
            msg = (
                "OpenAI's chat completions API does not support stateful "
                "API. Please use OpenAI's Responses API instead."
            )
            raise NotImplementedError(msg)
        args = self.prepare_call_args(
            prompt, model_config, uses_chat_completion_api=True
        )
        printing_mixin = printing_mixin_cls(config=args.model_config)
        printing_mixin.print_before_sending()
        config_kwargs = args.model_config.get_kwargs("cc")
        if args.system_message is not None:
            args.messages = [args.system_message, *args.messages]
        if prompt_log_callback is not None:
            prompt_log_callback(
                json.dumps(
                    {
                        "messages": args.messages,
                        "model_name": args.model_config.model_name,
                        "tools": args.tools,
                        "output_schema": args.output_schema,
                        "config_kwargs": config_kwargs,
                    }
                )
            )
        return args, printing_mixin, config_kwargs

    ############################################################################
    # RESPONSES IMPLEMENTATION
    ############################################################################

    async def _acall_response(
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
    ) -> AIResponse[OutputSchemaType]:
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
        args, printing_mixin, config_kwargs = self._prepare_response(
            prompt, model_config, printing_mixin_cls, prompt_log_callback
        )
        raw_response = (
            await self.client.responses.create(
                input=args.messages,
                model=args.model_config.model_name,
                text=args.output_schema or OAI_NOT_GIVEN,
                tools=args.tools or OAI_NOT_GIVEN,
                **config_kwargs,
            )
            if not args.model_config.mock_response_fn
            else await args.model_config.mock_response_fn(
                content=self._default_mock_msg
            )
        )
        if response_log_callback is not None:
            response_log_callback(raw_response.model_dump_json())
        ai_response = OAIRConverters.openai_response_to_ai_response(
            raw_response,
            prompt,
            args.model_config.model_name,
            return_incomplete=False,
            output_schema_was_converted_to_item_object=args.output_schema_was_converted_to_item_object,
        )
        printing_mixin.clean_after_receiving()
        return ai_response

    async def _acall_stream_response(
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
    ) -> AIResponse[OutputSchemaType]:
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
        args, printing_mixin, config_kwargs = self._prepare_response(
            prompt, model_config, printing_mixin_cls, prompt_log_callback
        )
        if args.model_config.mock_stream_response_fn:
            response_stream = await args.model_config.mock_stream_response_fn()
        else:  # pragma: no cover
            response_stream = await self.client.responses.create(
                model=args.model_config.model_name,
                input=args.messages,
                tools=args.tools or OAI_NOT_GIVEN,
                stream=True,
                text=args.output_schema or OAI_NOT_GIVEN,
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
                    args.model_config.model_name,
                    return_incomplete=True,
                )

            else:
                maybe_incomplete_ai_response = (
                    OAIRConverters.openai_chunk_to_ai_response(
                        chunk,
                        prompt,
                        model_name=args.model_config.model_name,
                        cu_config=prompt.computer_use_config,
                    )
                )
                if maybe_incomplete_ai_response is not None:
                    ai_response += maybe_incomplete_ai_response
            printing_mixin.write_preview_response(ai_response)

        printing_mixin.clean_after_receiving()
        return ai_response.complete(
            output_schema_was_converted_to_item_object=args.output_schema_was_converted_to_item_object,
        )

    def _prepare_response(
        self,
        prompt: AIPrompt[Any],  # pyright: ignore[reportExplicitAny]
        model_config: OpenAIModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
    ) -> tuple[
        OpenAIModelResponseCallArgs,
        AIModelPrintingMixin,
        OpenAIModelResponseSpec,
    ]:
        args = self.prepare_call_args(
            prompt,
            model_config,
            uses_chat_completion_api=False,
            computer_use_mode=prompt.computer_use_config is not None,
            previous_messages_id=prompt.previous_messages_id,
        )
        if (
            args.model_config.model_name in _REASONING_MODEL_NAMES
            and args.model_config.reasoning_summary is None
        ):
            args.model_config.reasoning_summary = "detailed"
        config_kwargs = args.model_config.get_kwargs("response")
        config_kwargs, args.messages = (
            self._account_for_system_message_response(
                config_kwargs, args.messages, args.system_message
            )
        )

        printing_mixin = printing_mixin_cls(config=args.model_config)
        printing_mixin.print_before_sending()

        if prompt_log_callback is not None:
            prompt_log_callback(
                json.dumps(
                    {
                        "messages": args.messages,
                        "model_name": args.model_config.model_name,
                        "tools": args.tools,
                        "output_schema": args.output_schema,
                        "config_kwargs": config_kwargs,
                    }
                )
            )
        return args, printing_mixin, config_kwargs

    @staticmethod
    def _account_for_system_message_response(
        config_kwargs: OpenAIModelResponseSpec,
        messages: ResponseInputParam,
        system_message: EasyInputMessageParam | None,
    ) -> tuple[OpenAIModelResponseSpec, ResponseInputParam]:
        """Account for the system message in the response API.

        If the system message is the first message, we need to add it to the
        messages. Otherwise, we need to add the instructions to the config
        kwargs.

        Args:
            config_kwargs: The configuration to use for the OpenAI model.
            messages: The messages to send to the OpenAI model.
            system_message: The system message to send to the OpenAI model.

        Returns:
            (OpenAIModelResponseSpec): The updated configuration.
            (list[EasyInputMessageParam]): The updated messages.

        Raises:
            ValueError: If the system message is not a string.
        """
        if system_message is None:
            return config_kwargs, messages
        if config_kwargs.get("previous_response_id") is None:
            messages = [system_message, *messages]
        else:
            if not isinstance(system_message["content"], str):
                msg = "The system message must be a string."
                raise ValueError(msg)
            config_kwargs["instructions"] = system_message["content"]
        return config_kwargs, messages

    ###########################################################################
    # CONVERSION METHODS
    ###########################################################################

    @overload  # type: ignore[override]
    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: ModelConfig | ModelConfigTD | None = None,
        *,
        uses_chat_completion_api: Literal[False],
        computer_use_mode: bool = False,
        previous_messages_id: str | None = None,
    ) -> OpenAIModelResponseCallArgs: ...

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
        previous_messages_id: None = None,
    ) -> OpenAIModelCCCallArgs: ...

    @override
    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: ModelConfig | ModelConfigTD | None = None,
        *,
        uses_chat_completion_api: bool = False,
        computer_use_mode: bool = False,
        previous_messages_id: str | None = None,
    ) -> OpenAIModelResponseCallArgs | OpenAIModelCCCallArgs:
        if uses_chat_completion_api:
            msg: str
            if computer_use_mode:
                msg = (
                    "OpenAI's chat completions API does not support computer "
                    "use mode. Please use OpenAI's Responses API instead."
                )
            elif previous_messages_id is not None:
                msg = (
                    "OpenAI's chat completions API does not support stateful "
                    "capabilities. Please use OpenAI's Responses API instead."
                )
            else:
                return cast(
                    "OpenAIModelCCCallArgs",
                    super().prepare_call_args(
                        prompt,
                        user_provided_config,
                        computer_use_mode=computer_use_mode,
                        previous_messages_id=previous_messages_id,
                    ),
                )
            logger.error(msg)
            raise ValueError(msg)

        args = cast(
            "OpenAIModelResponseCallArgs",
            super().prepare_call_args(
                prompt,
                user_provided_config,
                computer_use_mode=computer_use_mode,
                previous_messages_id=previous_messages_id,
            ),
        )
        if (
            computer_use_mode
            and args.model_config.model_name != "computer-use-preview"
        ):
            logger.warning(
                "The model name %s is not supported for computer use mode. "
                "Using computer-use-preview instead.",
                args.model_config.model_name,
            )
            args.model_config.model_name = "computer-use-preview"
        return args

    @override
    def convert_messages_to_ai_model_format(
        self,
        prompt: AIPrompt,
        config: ModelConfig,
        *,
        only_new_messages: bool = False,
    ) -> list[ChatCompletionMessageParam] | ResponseInputParam:
        messages_to_convert = (
            prompt.new_messages if only_new_messages else prompt.messages
        )
        messages = (
            prompt.remove_image_content_parts(messages_to_convert)
            if config.model_name in _NO_IMAGE_INPUT_MODEL_NAMES
            else messages_to_convert
        )
        if self.uses_chat_completion_api:
            return OAICCConverters.ai_prompt_messages_to_openai_messages(
                messages
            )
        return OAIRConverters.ai_prompt_messages_to_openai_messages(messages)

    @override
    def convert_tools_to_ai_model_format(
        self,
        prompt: AIPrompt,
        config: ModelConfig,
    ) -> list[ChatCompletionToolParam] | list[ToolParam] | None:
        if self.uses_chat_completion_api:
            return OAICCConverters.ai_prompt_tools_to_openai_tools(prompt.tools)
        return OAIRConverters.ai_prompt_tools_to_openai_tools(prompt)

    @override
    def convert_system_message_to_ai_model_format(
        self,
        system_message: SystemAIMessage,
        config: ModelConfig,
    ) -> (
        ChatCompletionSystemMessageParam | ChatCompletionDeveloperMessageParam
    ) | EasyInputMessageParam:
        if self.uses_chat_completion_api:
            return OAICCConverters.system_message_to_openai_system_message(
                system_message,
                model_name=config.model_name or None,
            )
        return OAIRConverters.system_message_to_openai_message(
            system_message,
            model_name=config.model_name or None,
        )

    @override
    def convert_output_schema_to_ai_model_format(
        self, prompt: AIPrompt, config: ModelConfig
    ) -> (
        tuple[ResponseTextConfigParam | ResponseFormatJSONSchema, bool]
        | tuple[None, Literal[False]]
    ):
        if prompt.output_schema_type_adapter is None:
            return None, False
        schema_as_type_adapter = cast(
            "TypeAdapter[ParamType]", prompt.output_schema_type_adapter
        )
        if not self.uses_chat_completion_api:
            return OAIRConverters.convert_output_schema_to_openai_output_schema(
                schema_as_type_adapter,
                strict_mode=True,
            )
        return OAICCConverters.convert_output_schema_to_openai_output_schema(
            schema_as_type_adapter,
            strict_mode=True,
        )
