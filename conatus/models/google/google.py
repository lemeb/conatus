"""Google/Gemini models."""
# pyright: reportIncompatibleVariableOverride=false
# Fine to have private methods with many positional arguments
# ruff: noqa: PLR0917

import base64
import json
import sys
from collections.abc import AsyncIterator, Callable, Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, cast

from google import (  # type: ignore[import-untyped] # pyright: ignore[reportMissingTypeStubs]
    genai,
)
from google.genai import (  # type: ignore[import-untyped] # pyright: ignore[reportMissingTypeStubs]
    types,
)

from conatus._types import ParamType
from conatus.models.base import AIModelCallArgs, BaseAIModel
from conatus.models.config import ModelConfig, ModelConfigTD
from conatus.models.google.conversion import GoogleConverters
from conatus.models.inputs_outputs.messages import SystemAIMessage
from conatus.models.inputs_outputs.prompt import AIPrompt, OutputSchemaType
from conatus.models.inputs_outputs.response import (
    AIResponse,
    IncompleteAIResponse,
)
from conatus.models.names import ModelName, ModelType, ProviderName
from conatus.models.printing import AIModelPrintingMixin
from conatus.utils.logger import logger
from conatus.utils.run_async import run_async

if TYPE_CHECKING:
    from pydantic import TypeAdapter

if sys.version_info >= (3, 12):
    from typing import TypedDict, override
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
        override,
    )

DEFAULT_GOOGLE_MODEL_NAME = "gemini-2.0-flash"
"""The default name of the Google GenAI model to use."""

DEFAULT_GOOGLE_MAX_TOKENS = 1024
"""The default maximum number of tokens to generate for Google Genai."""


class GoogleModelSpec(TypedDict, total=False):
    """The specification for a Google GenAI API call.

    Note that unlike [`AnthropicModelSpec`
    ][conatus.models.anthropic.anthropic.AnthropicModelSpec],
    [`OpenAIModelCCSpec`][conatus.models.open_ai.open_ai.OpenAIModelCCSpec],
    or [`OpenAIModelResponseSpec`
    ][conatus.models.open_ai.open_ai.OpenAIModelResponseSpec],
    the sentinel indicating that an argument is not given is just
    [`None`][None].
    """

    system_instruction: str
    """The system message."""

    max_output_tokens: int
    """Maximum amount of tokens that can be generated."""

    response_schema: types.SchemaDict
    """The structured output schema."""

    response_mime_type: str
    """The MIME type of the response."""

    tools: list[types.ToolDict]
    """The tools."""

    automatic_function_calling: types.AutomaticFunctionCallingConfigDict
    """Whether to automatically call functions.

    Should be disabled, given the amount of control we need over the
    function calling.
    """


@dataclass
class GoogleModelConfig(ModelConfig):
    """The configuration for an Google Gen AI call, with defaults."""

    max_tokens: int = DEFAULT_GOOGLE_MAX_TOKENS
    """The maximum number of tokens to generate."""

    model_name: str = DEFAULT_GOOGLE_MODEL_NAME
    """The name of the model to use."""


@dataclass
class GoogleModelCallArgs(AIModelCallArgs):
    """The arguments for the call to the Google GenAI API."""

    model_config: GoogleModelConfig
    """The configuration for the AI model."""

    system_message: str | None
    """The system message for the AI model."""

    messages: list[types.Content]
    """The messages for the AI model."""

    tools: Iterable[types.FunctionDeclarationDict] | None
    """The tools for the AI model."""

    output_schema: types.SchemaDict | None
    """The output schema for the AI model."""

    output_schema_was_converted_to_item_object: bool = False
    """Whether the output schema was converted to an item object."""


@dataclass
class GoogleAIModel(BaseAIModel):
    """Google GenAI model."""

    model_config: GoogleModelConfig
    """The configuration for the Google GenAI model."""

    client: genai.Client
    """The Google GenAI client."""

    provider: ProviderName = "google"
    """The provider name."""

    api_key_env_variable: str = "GOOGLE_API_KEY"
    """The environment variable that contains the API key."""

    def __init__(
        self,
        model_config: GoogleModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        client: genai.Client | None = None,
        *,
        get_default_client_if_not_given: bool = True,
        api_key: str | None = None,
        model_name: str | None = None,
        model_type: ModelType | None = None,
    ) -> None:
        """Initialize the Google GenAI model.

        Args:
            model_config: The configuration for the Google GenAI model. This can
                be a [`GoogleModelConfig`
                ][conatus.models.google.GoogleModelConfig] object, a
                [`ModelConfig`][conatus.models.base.ModelConfig] object, or a
                dictionary.
            client: The client to use. If not provided, a new client will be
                created.
            get_default_client_if_not_given: Whether to get the default client
                if not provided.
            api_key: The API key to use. If not provided, it will be read from
                the `GOOGLE_API_KEY` environment variable. If `client` is
                provided, `api_key` will be ignored.
            model_name: The name of the model to use. If not provided, it will
                be set to the default model name.
            model_type: The type of model to use. This is used to determine the
                model name only if `model_name` is not provided. If provided,
                overrides any model type in the config.
        """
        super().__init__(
            model_config=model_config,
            client=client,
            api_key=api_key,
            model_name=model_name,
            model_type=model_type,
            get_default_client_if_not_given=get_default_client_if_not_given,
        )
        logger.info(
            "Initializing Google GenAI model: %s", self.model_config.model_name
        )

    @override
    def default_client(
        self,
        model_config: ModelConfig,
        api_key: str | None,
        **kwargs: ParamType,
    ) -> genai.Client:
        """Return the default client for the Google GenAI model.

        Args:
            model_config: The configuration for the Google GenAI model.
            api_key: The API key for the Google GenAI model.
            **kwargs: Additional arguments to pass to the Google GenAI client.
        """
        api_key = api_key or model_config.api_key or self.get_api_key()
        return genai.Client(api_key=api_key)

    @override
    def default_config(self) -> GoogleModelConfig:
        """Return the default configuration for the model."""
        return GoogleModelConfig()

    @classmethod
    @override
    def default_model_name(
        cls, model_type: ModelType | None
    ) -> ModelName | None:
        """Get the default model name for the Google model.

        Args:
            model_type: The type of model to use.

        Returns:
            The default model name for the Google model.

        Raises:
            ValueError: If the model type is `computer_use`.
        """
        if model_type is None:
            return None
        match model_type:
            case "chat":
                return "google:gemini-2.5-pro-preview-03-25"
            case "execution":
                return "google:gemini-2.5-flash-preview-04-17"
            case "computer_use":
                msg = "Google does not support computer use models"
                raise ValueError(msg)
            case "reasoning":
                return "google:gemini-2.5-pro-preview-03-25"

    @override
    def call(  # type: ignore[override]
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: GoogleModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]:
        """Call the Google model using the standardized prompt and response.

        ```python
        from conatus import AIPrompt
        from conatus.models.google import GoogleAIModel

        model = GoogleAIModel()
        prompt = AIPrompt("Hello, how are you?")
        response = model.call(prompt)
        ```

        Args:
            prompt: The prompt to send to the Google model.
            model_config: The configuration to use for the Google model.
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
            **kwargs: Additional arguments to pass to the Google model.

        Returns:
            The response from the Google model.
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
        model_config: GoogleModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]:
        """Call the Google model using the standardized prompt and response.

        For its async counterpart, see [`acall`
        ][conatus.models.google.GoogleAIModel.acall].

        Args:
            prompt: The prompt to send to the Google model.
            model_config: The configuration to use for the Google model.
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
            **kwargs: Additional arguments to pass to the Google model.

        Returns:
            The response from the Google model.
        """
        args, printing_mixin, config_kwargs = self._prepare_google(
            prompt, model_config, printing_mixin_cls, prompt_log_callback
        )
        response = await self.client.aio.models.generate_content(
            model=args.model_config.model_name,
            contents=list(args.messages),
            config=types.GenerateContentConfigDict(**config_kwargs),  # pyright: ignore[reportArgumentType]
        )
        if response_log_callback is not None:
            response_log_callback(response.model_dump_json())
        ai_response = GoogleConverters.google_response_to_ai_response(
            response, prompt
        )
        printing_mixin.clean_after_receiving()
        self._refresh_client()
        return ai_response.complete(
            output_schema_was_converted_to_item_object=args.output_schema_was_converted_to_item_object
        )

    @override
    def call_stream(
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: GoogleModelConfig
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
        model_config: GoogleModelConfig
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
        args, printing_mixin, config_kwargs = self._prepare_google(
            prompt, model_config, printing_mixin_cls, prompt_log_callback
        )
        response_stream: AsyncIterator[
            types.GenerateContentResponse
        ] = await self.client.aio.models.generate_content_stream(  # pyright: ignore[reportAssignmentType]
            model=args.model_config.model_name,
            contents=list(args.messages),
            config=types.GenerateContentConfigDict(**config_kwargs),  # pyright: ignore[reportArgumentType]
        )
        ai_response = IncompleteAIResponse(prompt=prompt)
        async for chunk in response_stream:
            if response_log_callback_stream is not None:
                response_log_callback_stream(chunk.model_dump_json())
            ai_response += GoogleConverters.google_response_to_ai_response(
                chunk, prompt
            )
            printing_mixin.write_preview_response(ai_response)
        printing_mixin.clean_after_receiving()
        self._refresh_client()
        return ai_response.complete(
            output_schema_was_converted_to_item_object=args.output_schema_was_converted_to_item_object
        )

    def _prepare_google(
        self,
        prompt: AIPrompt[Any],  # pyright: ignore[reportExplicitAny]
        model_config: GoogleModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
    ) -> tuple[GoogleModelCallArgs, AIModelPrintingMixin, GoogleModelSpec]:
        args = self.prepare_call_args(
            prompt,
            model_config,
            computer_use_mode=prompt.computer_use_config is not None,
            previous_messages_id=prompt.previous_messages_id,
        )
        config_kwargs = args.model_config.to_kwargs(
            specification=GoogleModelSpec,
            not_given_sentinel=None,
        )
        if args.system_message is not None:
            config_kwargs["system_instruction"] = args.system_message
        if args.output_schema is not None:
            config_kwargs["response_schema"] = args.output_schema
            config_kwargs["response_mime_type"] = "application/json"
        if args.tools is not None:
            config_kwargs["tools"] = [
                types.ToolDict(function_declarations=list(args.tools))
            ]
        config_kwargs["automatic_function_calling"] = (
            types.AutomaticFunctionCallingConfigDict(disable=True)
        )

        printing_mixin = printing_mixin_cls(config=args.model_config)
        printing_mixin.print_before_sending()

        if prompt_log_callback is not None:
            messages_dump: list[types.ContentDict] = [
                cast(
                    "types.ContentDict",  # pyright: ignore[reportInvalidCast]
                    m.model_dump(),
                )
                for m in args.messages
            ]
            # NOTE: We're ensuring that bytes are converted to a string
            # before we use json.dumps
            for m in messages_dump:
                # NOTE: Looks ugly, I know. This is because we're navigating
                # nested types with keys that can be missing or equal to
                # None; this ensures we don't get KeyErrors or TypeErrors.
                for part in m.get("parts", []) or []:
                    inline_data = (part or {}).get("inline_data", {}) or {}
                    blob_data = inline_data.get("data", None)
                    if blob_data is not None:
                        inline_data["data"] = base64.b64encode(  # pyright: ignore[reportGeneralTypeIssues]
                            blob_data
                        ).decode()
            prompt_log_callback(
                json.dumps(
                    {
                        "messages": messages_dump,
                        "model_name": args.model_config.model_name,
                        "tools": args.tools,
                        "output_schema": args.output_schema,
                        "config_kwargs": dict(config_kwargs),
                    }
                )
            )
        return args, printing_mixin, config_kwargs

    @override
    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: ModelConfig | ModelConfigTD | None = None,
        *,
        computer_use_mode: bool = False,
        previous_messages_id: str | None = None,
    ) -> GoogleModelCallArgs:
        return cast(
            "GoogleModelCallArgs",
            super().prepare_call_args(
                prompt,
                user_provided_config,
                computer_use_mode=computer_use_mode,
                previous_messages_id=None,
            ),
        )

    @override
    def convert_messages_to_ai_model_format(
        self,
        prompt: AIPrompt,
        config: ModelConfig,
        *,
        only_new_messages: bool = False,
    ) -> list[types.Content]:
        messages_to_convert = (
            prompt.new_messages if only_new_messages else prompt.messages
        )
        return GoogleConverters.ai_prompt_to_google_messages(
            messages_to_convert
        )

    @override
    def convert_tools_to_ai_model_format(
        self,
        prompt: AIPrompt,
        config: ModelConfig,
    ) -> list[types.FunctionDeclarationDict] | None:
        return GoogleConverters.ai_prompt_tools_to_google_tools(prompt)

    @override
    def convert_system_message_to_ai_model_format(
        self,
        system_message: SystemAIMessage,
        config: ModelConfig,
    ) -> str:
        """Convert the system message to the AI model format.

        This method is meant to be overridden by subclasses.

        Args:
            system_message: The system message to convert.
            config: The configuration for the AI model.

        Returns:
            The converted system message.
        """
        return system_message.content

    @override
    def convert_output_schema_to_ai_model_format(
        self,
        prompt: AIPrompt,
        config: ModelConfig,
    ) -> tuple[types.SchemaDict, bool] | tuple[None, Literal[False]]:
        if prompt.output_schema_type_adapter is None:
            return None, False
        return GoogleConverters.convert_output_schema_to_google_tool(
            cast("TypeAdapter[ParamType]", prompt.output_schema_type_adapter),
            strict_mode=False,
        )

    def _refresh_client(self) -> None:
        """Refresh the client."""
        del self.client
        self.client = self.default_client(
            model_config=self.model_config,
            api_key=self.get_api_key(),
        )

    def __del__(self) -> None:
        """Destructor for the Google GenAI model.

        This is called when the object is deleted.
        """
        if hasattr(self, "client") and self.client is not None:  # pyright: ignore[reportUnnecessaryComparison]
            del self.client
