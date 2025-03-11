"""OpenAI models."""
# pyright: reportIncompatibleVariableOverride=false

import sys
from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, cast

from openai import NOT_GIVEN, AsyncOpenAI, NotGiven
from openai.types import CompletionUsage as OpenAICompletionUsage
from openai.types.chat import (
    ChatCompletion,
    ChatCompletionAssistantMessageParam,
    ChatCompletionContentPartImageParam,
    ChatCompletionContentPartParam,
    ChatCompletionContentPartRefusalParam,
    ChatCompletionContentPartTextParam,
    ChatCompletionDeveloperMessageParam,
    ChatCompletionMessage,
    ChatCompletionMessageParam,
    ChatCompletionMessageToolCallParam,
    ChatCompletionSystemMessageParam,
    ChatCompletionToolMessageParam,
    ChatCompletionToolParam,
    ChatCompletionUserMessageParam,
)
from openai.types.chat.chat_completion_chunk import (
    ChatCompletionChunk,
    ChoiceDelta,
)
from openai.types.chat.chat_completion_content_part_image_param import ImageURL
from openai.types.chat.chat_completion_message_tool_call_param import Function

from conatus._types import ParamType, SimpleDict
from conatus.actions.json_schema import generate_openai_json_schema
from conatus.models.base import BaseAIModel
from conatus.models.config import ModelConfig
from conatus.models.messages import (
    AIMessage,
    AIPrompt,
    AIResponse,
    AIToolSpecification,
    AssistantAIMessage,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    CompletionUsage,
    DeveloperAIMessage,
    FinishReasons,
    IncompleteAIResponse,
    IncompleteAIToolCall,
    IncompleteAssistantAIMessage,
    IncompleteAssistantAIMessageContentPart,
    IncompleteAssistantAIMessageContentTextPart,
    IncompleteAssistantAIMessageContentToolCallPart,
    SystemAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)
from conatus.models.mocks.open_ai import MockChatCompletion, mock_stream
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
    from openai.types.chat.chat_completion_assistant_message_param import (
        ContentArrayOfContentPart,
    )


DEFAULT_OPENAI_MODEL_NAME = "gpt-4o"
"""The default model name.

This is not a stable API. At any given release, the default model
name may change based on OpenAI's latest model releases. If you need
to specify a model name, please do so in the `config` argument.
"""

DEFAULT_OPENAI_MAX_TOKENS = 4096
"""The default maximum number of tokens."""

DEFAULT_OPENAI_TEMPERATURE = NOT_GIVEN
"""The default temperature value.

By default, we do not set a temperature value, and let the API figure out the
right temperature.
"""

DEFAULT_OPENAI_TIMEOUT = NOT_GIVEN
"""The default timeout value.

By default, we do not set a timeout value, and defer to the API's default.
"""

DEFAULT_OPENAI_USE_MOCK = False
"""The default use mock value."""


class OpenAIModelCallFuncSpec(TypedDict):
    """The arguments expected by the OpenAI client's call method.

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


@dataclass
class OpenAIModelConfig(ModelConfig):
    """The configuration for an OpenAI model, with defaults."""

    model_name: str = DEFAULT_OPENAI_MODEL_NAME
    """The name of the model to use."""

    max_tokens: int = DEFAULT_OPENAI_MAX_TOKENS
    """The maximum number of tokens to use."""

    temperature: float | NotGiven = NOT_GIVEN  # type: ignore[assignment]
    """The temperature to use."""

    use_mock: bool = DEFAULT_OPENAI_USE_MOCK
    """Whether to use a mock response.

    If so, we will use [`MockChatCompletion`
    ][conatus.models.mocks.open_ai.MockChatCompletion] objects to mock the
    response.
    """

    timeout: float | NotGiven | None = NOT_GIVEN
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

    @override
    def to_kwargs(  # type: ignore[override] # pyright: ignore[reportIncompatibleMethodOverride]
        self,
        specification: type[OpenAIModelCallFuncSpec] = OpenAIModelCallFuncSpec,
        not_given_sentinel: object = NOT_GIVEN,
    ) -> OpenAIModelCallFuncSpec:
        """Convert the configuration to a dictionary of keyword arguments.

        Args:
            specification: The specification to use.
            not_given_sentinel: The sentinel to use for not given values.

        Returns:
            The dictionary, according to the OpenAI Model function spec.
        """
        kwargs_to_pass = super().to_kwargs(
            specification=specification,
            not_given_sentinel=not_given_sentinel,
        )
        if (
            self.model_name in {"o3-mini", "o1", "o1-mini"}
            and "max_tokens" in kwargs_to_pass
        ):
            kwargs_to_pass["max_completion_tokens"] = kwargs_to_pass[
                "max_tokens"
            ]
            kwargs_to_pass["max_tokens"] = NOT_GIVEN
        return kwargs_to_pass


@dataclass
class OpenAIModel(BaseAIModel):
    """OpenAI model."""

    config: OpenAIModelConfig
    """The configuration for the OpenAI model."""

    client: AsyncOpenAI
    """The OpenAI client."""

    api_key_env_variable: str = "OPENAI_API_KEY"
    """The environment variable that contains the API key."""

    _default_mock_msg: str = "hi, how are you?"

    def __init__(
        self,
        config: OpenAIModelConfig
        | ModelConfig
        | dict[str, int | bool | str | float]
        | None = None,
        client: AsyncOpenAI | None = None,
        *,
        get_default_client_if_not_given: bool = True,
        api_key: str | None = None,
        model_name: str | None = None,
    ) -> None:
        """Initialize the OpenAI model.

        Args:
            config: The configuration for the OpenAI model. This can be a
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
        """
        super().__init__(
            config=config,
            client=client,
            api_key=api_key,
            model_name=model_name,
            get_default_client_if_not_given=get_default_client_if_not_given,
        )
        logger.info("Initializing OpenAI model: %s", self.config.model_name)

    @override
    def default_client(
        self,
        config: ModelConfig,
        **kwargs: ParamType,
    ) -> AsyncOpenAI:
        """Return the default client for the OpenAI model.

        Args:
            config: The configuration for the OpenAI model.
            **kwargs: Additional arguments to pass to the OpenAI client.

        Returns:
            The OpenAI client.
        """
        api_key = config.api_key or self.get_api_key()
        return AsyncOpenAI(api_key="fake" if config.use_mock else api_key)

    @override
    def default_config(self) -> OpenAIModelConfig:
        """Return the default configuration for the model."""
        return OpenAIModelConfig()

    @override
    def call(
        self,
        prompt: AIPrompt,
        config: OpenAIModelConfig
        | ModelConfig
        | dict[str, int | bool | str | float]
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Call the OpenAI model using the standardized prompt and response.

        ```python
        from conatus.models.open_ai import OpenAIModel
        from conatus.models.messages import AIPrompt

        model = OpenAIModel()
        prompt = AIPrompt("Hello, how are you?")
        response = model.call(prompt)
        ```

        Args:
            prompt: The prompt to send to the OpenAI model.
            config: The configuration to use for the OpenAI model. Passing a
                dictionary is recommended, so that users don't unintentionally
                re-establish default values.
            printing_mixin_cls: The class to use for printing.
            **kwargs: Additional arguments to pass to the OpenAI model.

        Returns:
            The response from the OpenAI model.
        """
        return run_async(
            self.acall(
                prompt, config, printing_mixin_cls=printing_mixin_cls, **kwargs
            )
        )

    @override
    async def acall(
        self,
        prompt: AIPrompt,
        config: OpenAIModelConfig
        | ModelConfig
        | dict[str, int | bool | str | float]
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Call the OpenAI model using the standardized prompt and response.

        Args:
            prompt: The prompt to send to the OpenAI model.
            config: The configuration to use for the OpenAI model. Passing a
                dictionary is recommended, so that users don't unintentionally
                re-establish default values.
            printing_mixin_cls: The class to use for printing.
            **kwargs: Additional arguments to pass to the OpenAI model.

        Returns:
            The response from the OpenAI model.
        """
        config, messages, tools = self.prepare_call_args(prompt, config)
        printing_mixin = printing_mixin_cls(config=config, prompt=prompt)
        printing_mixin.print_before_sending()
        raw_response = (
            await self.client.chat.completions.create(
                messages=messages,
                model=config.model_name,
                tools=tools or NOT_GIVEN,
                **config.to_kwargs(
                    specification=OpenAIModelCallFuncSpec,
                    not_given_sentinel=NOT_GIVEN,
                ),
            )
            if not config.use_mock
            else MockChatCompletion(self._default_mock_msg)
        )
        ai_response = self._openai_response_to_ai_response(
            raw_response, prompt, config.model_name
        )
        printing_mixin.clean_after_receiving()
        await self.client.close()
        return ai_response

    @override
    def call_stream(
        self,
        prompt: AIPrompt,
        config: OpenAIModelConfig
        | ModelConfig
        | dict[str, int | bool | str | float]
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Call the OpenAI model using the standardized prompt and response.

        Args:
            prompt: The prompt to send to the OpenAI model.
            config: The configuration to use for the OpenAI model.
            printing_mixin_cls: The class to use for printing.
            **kwargs: Additional arguments to pass to the OpenAI model.

        Returns:
            The response from the OpenAI model.
        """
        return run_async(
            self.acall_stream(
                prompt, config, printing_mixin_cls=printing_mixin_cls, **kwargs
            )
        )

    @override
    async def acall_stream(
        self,
        prompt: AIPrompt,
        config: OpenAIModelConfig
        | ModelConfig
        | dict[str, int | bool | str | float]
        | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Call the OpenAI model using the standardized prompt and response.

        Args:
            prompt: The prompt to send to the OpenAI model.
            config: The configuration to use for the OpenAI model.
            printing_mixin_cls: The class to use for printing.
            **kwargs: Additional arguments to pass to the OpenAI model.

        Returns:
            The response from the OpenAI model.
        """
        config, messages, tools = self.prepare_call_args(prompt, config)
        printing_mixin = printing_mixin_cls(config=config, prompt=prompt)
        printing_mixin.print_before_sending()
        if config.use_mock:  # pragma: no branch
            response_stream = await mock_stream(0.001)
        # We don't cover this since this is an network API call
        else:  # pragma: no cover
            response_stream = await self.client.chat.completions.create(  # type: ignore[call-overload]
                messages=messages,
                model=cast("ChatModel | str", config.model_name),
                tools=cast("Iterable[ChatCompletionToolParam]", tools)
                or NOT_GIVEN,
                stream=True,
                stream_options={"include_usage": True},
                **config.to_kwargs(
                    specification=OpenAIModelCallFuncSpec,
                    not_given_sentinel=NOT_GIVEN,
                ),
            )
        ai_response = IncompleteAIResponse(messages_sent=prompt.messages)
        async for chunk in response_stream:
            ai_response += self._openai_chunk_to_ai_response(
                chunk, prompt, config.model_name
            )
            printing_mixin.write_preview_response(ai_response)

        printing_mixin.clean_after_receiving()
        await self.client.close()
        return ai_response.complete()

    @override
    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: ModelConfig | SimpleDict | None = None,
    ) -> tuple[
        OpenAIModelConfig,
        Iterable[ChatCompletionMessageParam],
        Iterable[ChatCompletionToolParam] | None,
    ]:
        return cast(
            "tuple[OpenAIModelConfig, Iterable[ChatCompletionMessageParam], Iterable[ChatCompletionToolParam] | None]",  # noqa: E501
            super().prepare_call_args(prompt, user_provided_config),
        )

    @override
    def convert_messages_to_ai_model_format(
        self, messages: Iterable[AIMessage]
    ) -> list[ChatCompletionMessageParam]:
        return self._ai_prompt_messages_to_openai_messages(messages)

    @override
    def convert_tools_to_ai_model_format(
        self, tools: Iterable[AIToolSpecification] | None
    ) -> list[ChatCompletionToolParam] | None:
        return self._ai_prompt_tools_to_openai_tools(tools)

    # HELPER METHODS TO PREPARE MODELS BEFORE SENDING TO OPENAI

    @staticmethod
    def _assistant_message_to_openai_assistant_message(
        message: AssistantAIMessage,
    ) -> ChatCompletionAssistantMessageParam:
        """Convert an AssistantAIMessage to an OpenAI assistant message.

        Args:
            message: The AssistantAIMessage to convert.

        Returns:
            The OpenAI assistant message.
        """
        assistant_msg_content: list[ContentArrayOfContentPart] = []
        tool_calls: list[ChatCompletionMessageToolCallParam] = []
        for content_part in message.content:
            match content_part:
                case AssistantAIMessageContentTextPart():
                    assistant_msg_content.append(
                        ChatCompletionContentPartTextParam(
                            text=content_part.text,
                            type="text",
                        )
                    )
                # It's so rare to have a refusal that I couldn't even
                # find a way to test it.
                case AssistantAIMessageContentRefusalPart():  # pragma: no cover
                    assistant_msg_content.append(
                        ChatCompletionContentPartRefusalParam(
                            refusal=content_part.refusal,
                            type="refusal",
                        )
                    )
                # content_part -> AssistantAIMessageContentToolCallPart
                case _:  # pragma: no branch
                    tool_calls.append(
                        ChatCompletionMessageToolCallParam(
                            id=content_part.tool_call.id,
                            type="function",
                            function=Function(
                                name=content_part.tool_call.name,
                                arguments=content_part.tool_call.arguments_as_str,
                            ),
                        )
                    )
        assistant_content_to_send = (
            assistant_msg_content if len(assistant_msg_content) > 0 else None
        )
        partial_msg = ChatCompletionAssistantMessageParam(
            role="assistant",
            content=assistant_content_to_send,
        )
        if len(tool_calls) > 0:
            partial_msg["tool_calls"] = tool_calls
        return partial_msg

    @staticmethod
    def _user_message_to_openai_user_message(
        message: UserAIMessage,
    ) -> ChatCompletionUserMessageParam:
        """Convert a UserAIMessage to an OpenAI user message.

        Args:
            message: The UserAIMessage to convert.

        Returns:
            The OpenAI user message.
        """
        content_parts: list[ChatCompletionContentPartParam] = []
        if isinstance(message.content, str):
            return ChatCompletionUserMessageParam(
                role="user",
                content=message.content,
            )
        for content_part in message.content:
            match content_part:
                case UserAIMessageContentTextPart():
                    content_parts.append(
                        ChatCompletionContentPartTextParam(
                            text=content_part.text,
                            type="text",
                        )
                    )
                case UserAIMessageContentImagePart():  # pragma: no branch
                    content_parts.append(
                        ChatCompletionContentPartImageParam(
                            image_url=ImageURL(
                                url=content_part.image_data,
                                # If detail is None, we specify "auto"
                                # to let the model decide the best detail level
                                detail=content_part.detail or "auto",
                            ),
                            type="image_url",
                        )
                    )
        return ChatCompletionUserMessageParam(
            role="user",
            content=content_parts,
        )

    def _ai_message_to_openai_message(
        self, message: AIMessage
    ) -> ChatCompletionMessageParam:
        match message:
            case DeveloperAIMessage():
                return ChatCompletionDeveloperMessageParam(
                    role="developer",
                    content=message.content,
                )
            case SystemAIMessage():
                return ChatCompletionSystemMessageParam(
                    role="system",
                    content=message.content,
                )
            case ToolResponseAIMessage():
                return ChatCompletionToolMessageParam(
                    role="tool",
                    content=message.content,
                    # Empty string if no tool call ID
                    # (In general this shouldn't happen unless you)
                    # change AI provider mid-session)
                    tool_call_id=message.tool_call_id or "",
                )
            case AssistantAIMessage():
                return self._assistant_message_to_openai_assistant_message(
                    message
                )
            case UserAIMessage():  # pragma: no branch
                return self._user_message_to_openai_user_message(message)

    def _ai_prompt_messages_to_openai_messages(
        self, messages: Iterable[AIMessage]
    ) -> list[ChatCompletionMessageParam]:
        """Convert an AI prompt messages to OpenAI messages.

        Args:
            messages: The AI prompt messages to convert.

        Returns:
            The OpenAI messages.
        """
        openai_messages: list[ChatCompletionMessageParam] = []
        for message in messages:
            converted_message_or_messages = self._ai_message_to_openai_message(
                message
            )
            openai_messages.append(converted_message_or_messages)
        return openai_messages

    @staticmethod
    def _ai_prompt_tools_to_openai_tools(
        tools: Iterable[AIToolSpecification] | None,
    ) -> list[ChatCompletionToolParam] | None:
        """Convert an AI prompt tools to OpenAI tools.

        This leverages the `generate_openai_json_schema` function to convert the
        Pydantic model to an OpenAI-compatible JSON schema.

        Args:
            tools: The tools to convert to OpenAI tools.

        Returns:
            The OpenAI tools.
        """
        if tools is None:
            return None
        return [
            ChatCompletionToolParam(
                function=generate_openai_json_schema(
                    json_schema_pydantic_model=tool.json_schema_pydantic_model,
                ),
                type="function",
            )
            for tool in tools
        ]

    # HELPER METHODS TO CONVERT OPENAI RESPONSE TO OUR STANDARDIZED AI RESPONSE

    @staticmethod
    def _openai_finish_reason_to_finish_reason(
        finish_reason: Literal[
            "stop", "length", "tool_calls", "content_filter", "function_call"
        ]
        | None,
    ) -> FinishReasons | None:
        """Convert an OpenAI finish reason to a `FinishReasons`.

        Args:
            finish_reason: The OpenAI finish reason to convert.

        Returns:
            The FinishReasons.
        """
        mapping: dict[str, FinishReasons] = {
            "stop": "stop",
            "length": "length",
            "tool_calls": "tool_calls",
            "content_filter": "content_filter",
            "function_call": "tool_calls",
        }
        return mapping[finish_reason] if finish_reason else None

    def _openai_response_to_ai_response(
        self,
        raw_response: ChatCompletion,
        prompt: AIPrompt,
        model_name: str | None = None,
    ) -> AIResponse:
        """Convert an OpenAI response to an AIResponse.

        Args:
            raw_response: The OpenAI response to convert.
            prompt: The prompt that was used to generate the response.
            model_name: The model name of the response.

        Returns:
            The AIResponse.
        """
        return AIResponse(
            messages_sent=prompt.messages,
            message_received=(
                self._openai_assistant_message_to_assistant_ai_message(
                    raw_response.choices[0].message
                )
            ).complete(),
            finish_reason=self._openai_finish_reason_to_finish_reason(
                raw_response.choices[0].finish_reason
            ),
            usage=self._openai_usage_to_completion_usage(
                raw_response.usage,
                model_name=model_name,
            ),
        )

    def _openai_chunk_to_ai_response(
        self,
        chunk: ChatCompletionChunk,
        prompt: AIPrompt,
        model_name: str | None = None,
    ) -> IncompleteAIResponse:
        return IncompleteAIResponse(
            messages_sent=prompt.messages,
            message_received=(
                self._openai_assistant_message_to_assistant_ai_message(
                    chunk.choices[0].delta
                )
                if len(chunk.choices) > 0
                else IncompleteAssistantAIMessage()
            ),
            finish_reason=self._openai_finish_reason_to_finish_reason(
                chunk.choices[0].finish_reason
            )
            if len(chunk.choices) > 0
            else None,
            usage=self._openai_usage_to_completion_usage(
                chunk.usage,
                model_name=model_name,
            ),
        )

    @staticmethod
    def _openai_usage_to_completion_usage(
        usage: OpenAICompletionUsage | None,
        model_name: str | None = None,
    ) -> CompletionUsage:
        """Convert an OpenAI usage to a CompletionUsage.

        We default to 0 if the usage is None.

        Args:
            usage: The OpenAI usage to convert to a CompletionUsage.
            model_name: The model name of the completion usage.

        Returns:
            The CompletionUsage.
        """
        prompt_tokens = usage.prompt_tokens if usage else 0
        completion_tokens = usage.completion_tokens if usage else 0
        total_tokens = usage.total_tokens if usage else 0
        extra_fields: dict[str, int] | None = None
        if usage and (
            d := usage.completion_tokens_details
        ):  # pragma: no branch
            extra_fields = {
                "accepted_prediction_tokens": d.accepted_prediction_tokens or 0,
                "rejected_prediction_tokens": d.rejected_prediction_tokens or 0,
                "reasoning_tokens": d.reasoning_tokens or 0,
            }
        if usage and (pd := usage.prompt_tokens_details):  # pragma: no branch
            extra_fields = extra_fields or {}
            extra_fields["cached_tokens"] = pd.cached_tokens or 0

        return CompletionUsage(
            model_name=model_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            extra_fields=extra_fields,
        )

    @staticmethod
    def _openai_assistant_message_to_assistant_ai_message(
        raw_assistant_message: ChatCompletionMessage | ChoiceDelta,
    ) -> IncompleteAssistantAIMessage:
        """Convert an OpenAI assistant message to an AssistantAIMessage.

        Args:
            raw_assistant_message: The OpenAI assistant message to convert.

        Returns:
            The AssistantAIMessage.
        """
        all_content_parts: list[IncompleteAssistantAIMessageContentPart] = []
        # Add text content if present
        if raw_assistant_message.content:
            all_content_parts.append(
                IncompleteAssistantAIMessageContentTextPart(
                    text=raw_assistant_message.content,
                    type="text",
                )
            )
        if (
            raw_assistant_message.tool_calls
            and len(raw_assistant_message.tool_calls) > 0
        ):
            all_content_parts.extend(
                [
                    IncompleteAssistantAIMessageContentToolCallPart(
                        tool_call=IncompleteAIToolCall(
                            id=tool_call.id,
                            name=(
                                tool_call.function.name
                                if tool_call.function
                                else None
                            ),
                            returned_arguments=(
                                tool_call.function.arguments
                                if tool_call.function
                                else None
                            ),
                        ),
                    )
                    for tool_call in raw_assistant_message.tool_calls
                ]
            )
        return IncompleteAssistantAIMessage(
            content=all_content_parts,
            refusal=raw_assistant_message.refusal,
            role="assistant",
        )
