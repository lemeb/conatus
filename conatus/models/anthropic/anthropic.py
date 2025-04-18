"""Anthropic models."""
# pyright: reportIncompatibleVariableOverride=false
# OK to import private types from Anthropic
# ruff: noqa: PLC2701
# pyright: reportPrivateImportUsage=false
# Fine to have private methods with many positional arguments
# ruff: noqa: PLR0917

import asyncio
import json
import sys
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, cast

from anthropic._client import AsyncAnthropic
from anthropic._types import NOT_GIVEN as ANTHROPIC_NOT_GIVEN
from anthropic._types import NotGiven
from anthropic.types.anthropic_beta_param import AnthropicBetaParam
from anthropic.types.beta.beta_message_param import BetaMessageParam
from anthropic.types.beta.beta_tool_choice_param import BetaToolChoiceParam
from anthropic.types.beta.beta_tool_param import BetaToolParam
from anthropic.types.beta.beta_tool_union_param import BetaToolUnionParam

from conatus._types import ParamType
from conatus.models.anthropic.conversion import AnthropicConverters
from conatus.models.base import AIModelCallArgs, BaseAIModel
from conatus.models.config import ModelConfig, ModelConfigTD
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
    from anthropic import AsyncStream
    from anthropic.types.beta.beta_raw_message_stream_event import (
        BetaRawMessageStreamEvent,
    )
    from pydantic import TypeAdapter

if sys.version_info >= (3, 12):
    from typing import TypedDict, override
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
        override,
    )

DEFAULT_ANTHROPIC_MODEL_NAME = "claude-3-7-sonnet-latest"
"""The default name of the Anthropic model to use."""

DEFAULT_ANTHROPIC_MAX_TOKENS = 1024
"""The default maximum number of tokens to generate."""


class AnthropicModelSpec(TypedDict, total=False):
    """The specification for an Anthropic model."""

    betas: list[AnthropicBetaParam]
    """Beta features to enable."""

    system: str | NotGiven
    """The system message to use."""

    tool_choice: BetaToolChoiceParam | NotGiven
    """The tool choice to use."""


@dataclass
class AnthropicModelConfig(ModelConfig):
    """The configuration for an Anthropic model, with defaults."""

    max_tokens: int = DEFAULT_ANTHROPIC_MAX_TOKENS
    """The maximum number of tokens to generate."""

    model_name: str = DEFAULT_ANTHROPIC_MODEL_NAME
    """The name of the model to use."""


@dataclass
class AnthropicModelCallArgs(AIModelCallArgs):
    """The arguments for the call to the Anthropic API."""

    model_config: AnthropicModelConfig
    """The configuration for the AI model."""

    system_message: str | None
    """The system message for the AI model."""

    messages: Iterable[BetaMessageParam]
    """The messages for the AI model."""

    tools: Iterable[BetaToolUnionParam] | None
    """The tools for the AI model."""

    output_schema: BetaToolParam | None
    """The output schema for the AI model."""

    output_schema_was_converted_to_item_object: bool = False
    """Whether the output schema was converted to an item object."""


@dataclass
class AnthropicAIModel(BaseAIModel):
    """Anthropic model."""

    model_config: AnthropicModelConfig
    """The configuration for the Anthropic model."""

    client: AsyncAnthropic
    """The Anthropic client."""

    provider: ProviderName = "anthropic"
    """The provider name."""

    api_key_env_variable: str = "ANTHROPIC_API_KEY"
    """The environment variable that contains the API key."""

    def __init__(
        self,
        model_config: AnthropicModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        client: AsyncAnthropic | None = None,
        *,
        get_default_client_if_not_given: bool = True,
        api_key: str | None = None,
        model_name: str | None = None,
        model_type: ModelType | None = None,
    ) -> None:
        """Initialize the Anthropic model.

        Args:
            model_config: The configuration for the Anthropic model. This can
                be an [`AnthropicModelConfig`
                ][conatus.models.anthropic.AnthropicModelConfig] object, a
                [`ModelConfig`][conatus.models.base.ModelConfig] object, or a
                dictionary.
            client: The client to use. If not provided, a new client will be
                created.
            get_default_client_if_not_given: Whether to get the default client
                if not provided.
            api_key: The API key to use. If not provided, it will be read from
                the `ANTHROPIC_API_KEY` environment variable. If `client` is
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
            "Initializing Anthropic model: %s", self.model_config.model_name
        )

    @override
    def default_client(
        self,
        model_config: ModelConfig,
        api_key: str | None,
        **kwargs: ParamType,
    ) -> AsyncAnthropic:
        """Return the default client for the Anthropic model.

        Args:
            model_config: The configuration for the Anthropic model.
            api_key: The API key for the Anthropic model.
            **kwargs: Additional arguments to pass to the Anthropic client.
        """
        api_key = api_key or model_config.api_key or self.get_api_key()
        return AsyncAnthropic(api_key=api_key)

    @override
    def default_config(self) -> AnthropicModelConfig:
        """Return the default configuration for the model."""
        return AnthropicModelConfig()

    @classmethod
    @override
    def default_model_name(
        cls, model_type: ModelType | None
    ) -> ModelName | None:
        """Get the default model name for the Anthropic model.

        Args:
            model_type: The type of model to use.

        Returns:
            The default model name for the Anthropic model.
        """
        if model_type is None:
            return None
        match model_type:
            case "chat":
                return "anthropic:claude-3-7-sonnet-latest"
            case "execution":
                return "anthropic:claude-3-7-sonnet-latest"
            case "computer_use":
                return "anthropic:claude-3-7-sonnet-20250219"
            case "reasoning":
                return "anthropic:claude-3-7-sonnet-latest"

    def __del__(self) -> None:
        """Delete the model."""
        if getattr(self, "client", None):
            asyncio.run(self.client.close())

    @override
    def call(  # type: ignore[override]
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: AnthropicModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]:
        """Call the Anthropic model using the standardized prompt and response.

        ```python
        from conatus import AIPrompt
        from conatus.models.anthropic import AnthropicAIModel

        model = AnthropicAIModel()
        prompt = AIPrompt("Hello, how are you?")
        response = model.call(prompt)
        ```

        Args:
            prompt: The prompt to send to the Anthropic model.
            model_config: The configuration to use for the Anthropic model.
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
            **kwargs: Additional arguments to pass to the Anthropic model.

        Returns:
            The response from the Anthropic model.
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
        model_config: AnthropicModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback: Callable[[str], None] | None = None,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]:
        """Call the Anthropic model using the standardized prompt and response.

        For its async counterpart, see [`acall`
        ][conatus.models.anthropic.AnthropicAIModel.acall].

        Args:
            prompt: The prompt to send to the Anthropic model.
            model_config: The configuration to use for the Anthropic model.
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
            **kwargs: Additional arguments to pass to the Anthropic model.

        Returns:
            The response from the Anthropic model.
        """
        args, printing_mixin, config_kwargs = self._prepare_anthropic(
            prompt, model_config, printing_mixin_cls, prompt_log_callback
        )
        response = await self.client.beta.messages.create(
            model=args.model_config.model_name,
            messages=args.messages,
            stream=False,
            tools=args.tools or ANTHROPIC_NOT_GIVEN,
            max_tokens=args.model_config.max_tokens,
            **config_kwargs,
        )
        if response_log_callback is not None:
            response_log_callback(response.model_dump_json())
        ai_response = AnthropicConverters.anthropic_response_to_ai_response(
            response, prompt
        )
        printing_mixin.clean_after_receiving()
        return ai_response.complete(
            output_schema_was_converted_to_item_object=args.output_schema_was_converted_to_item_object
        )

    @override
    def call_stream(
        self,
        prompt: AIPrompt[OutputSchemaType],
        model_config: AnthropicModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]:
        """Call the Anthropic model using the standardized prompt and response.

        For its async counterpart, see [`acall_stream`
        ][conatus.models.anthropic.AnthropicAIModel.acall_stream].

        Args:
            prompt: The prompt to send to the Anthropic model.
            model_config: The configuration to use for the Anthropic model.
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
            **kwargs: Additional arguments to pass to the Anthropic model.

        Returns:
            The response from the Anthropic model.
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
        model_config: AnthropicModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
        response_log_callback_stream: Callable[[str], None] | None = None,
        **kwargs: ParamType,
    ) -> AIResponse[OutputSchemaType]:
        """Call the Anthropic model using the standardized prompt and response.

        For its sync counterpart, see [`call_stream`
        ][conatus.models.anthropic.AnthropicAIModel.call_stream].

        Args:
            prompt: The prompt to send to the Anthropic model.
            model_config: The configuration to use for the Anthropic model.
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
            **kwargs: Additional arguments to pass to the Anthropic model.

        Returns:
            The response from the Anthropic model.
        """
        args, printing_mixin, config_kwargs = self._prepare_anthropic(
            prompt, model_config, printing_mixin_cls, prompt_log_callback
        )
        response_stream: AsyncStream[
            BetaRawMessageStreamEvent
        ] = await self.client.beta.messages.create(
            model=args.model_config.model_name,
            messages=args.messages,
            stream=True,
            max_tokens=args.model_config.max_tokens,
            tools=args.tools or ANTHROPIC_NOT_GIVEN,
            **config_kwargs,
        )
        ai_response = IncompleteAIResponse(prompt=prompt)
        async for chunk in response_stream:
            if response_log_callback_stream is not None:
                response_log_callback_stream(chunk.model_dump_json())
            ai_response += (
                AnthropicConverters.anthropic_chunk_to_incomplete_ai_response(
                    chunk, prompt, args.model_config.model_name
                )
            )
            printing_mixin.write_preview_response(ai_response)
        printing_mixin.clean_after_receiving()
        return ai_response.complete(
            output_schema_was_converted_to_item_object=args.output_schema_was_converted_to_item_object
        )

    def _prepare_anthropic(
        self,
        prompt: AIPrompt[Any],  # pyright: ignore[reportExplicitAny]
        model_config: AnthropicModelConfig
        | ModelConfig
        | ModelConfigTD
        | None = None,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        prompt_log_callback: Callable[[str], None] | None = None,
    ) -> tuple[
        AnthropicModelCallArgs, AIModelPrintingMixin, AnthropicModelSpec
    ]:
        args = self.prepare_call_args(
            prompt,
            model_config,
            computer_use_mode=prompt.computer_use_config is not None,
            previous_messages_id=prompt.previous_messages_id,
        )
        config_kwargs = args.model_config.to_kwargs(
            specification=AnthropicModelSpec,
            not_given_sentinel=NotGiven,
        )
        if args.system_message is not None:
            config_kwargs["system"] = args.system_message
        if prompt.computer_use_config:
            config_kwargs["betas"] = ["computer-use-2025-01-24"]
        # NOTE: In this case, we mandate that the tool choice is the output
        # schema, and that the tool choice type is "tool".
        if args.output_schema is not None:
            args.tools = [args.output_schema]
            config_kwargs["tool_choice"] = {
                "type": "tool",
                "name": args.output_schema["name"],
            }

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

    @override
    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: ModelConfig | ModelConfigTD | None = None,
        *,
        computer_use_mode: bool = False,
        previous_messages_id: str | None = None,
    ) -> AnthropicModelCallArgs:
        return cast(
            "AnthropicModelCallArgs",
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
    ) -> list[BetaMessageParam]:
        messages_to_convert = (
            prompt.new_messages if only_new_messages else prompt.messages
        )
        return AnthropicConverters.ai_prompt_to_anthropic_messages(
            messages_to_convert
        )

    @override
    def convert_tools_to_ai_model_format(
        self,
        prompt: AIPrompt,
        config: ModelConfig,
    ) -> list[BetaToolUnionParam] | None:
        return AnthropicConverters.ai_prompt_tools_to_anthropic_tools(prompt)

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
    ) -> tuple[BetaToolParam, bool] | tuple[None, Literal[False]]:
        if prompt.output_schema_type_adapter is None:
            return None, False
        return AnthropicConverters.convert_output_schema_to_anthropic_tool(
            cast("TypeAdapter[ParamType]", prompt.output_schema_type_adapter),
            strict_mode=True,
        )
