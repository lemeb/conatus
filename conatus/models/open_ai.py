"""OpenAI models."""
# pyright: reportIncompatibleVariableOverride=false

import time
from collections.abc import Iterable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal, cast, override

from openai import NOT_GIVEN, NotGiven, OpenAI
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
from openai.types.chat.chat_completion import Choice
from openai.types.chat.chat_completion_content_part_image_param import ImageURL
from openai.types.chat.chat_completion_message_tool_call_param import Function

from conatus.actions.json_schema import generate_openai_json_schema
from conatus.models.base import BaseAIModel, ModelConfig
from conatus.models.messages import (
    AIMessage,
    AIPrompt,
    AIResponse,
    AIToolCall,
    AIToolSpecification,
    AssistantAIMessage,
    AssistantAIMessageContentPart,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    CompletionUsage,
    DeveloperAIMessage,
    FinishReasons,
    SystemAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)
from conatus.utils.logger import logger

if TYPE_CHECKING:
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

DEFAULT_OPENAI_STREAM = False
"""The default stream value."""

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


@dataclass
class OpenAIModelConfig(ModelConfig):  # type: ignore[override]
    """The configuration for an OpenAI model, with defaults."""

    model_name: str = DEFAULT_OPENAI_MODEL_NAME
    """The name of the model to use."""

    max_tokens: int = DEFAULT_OPENAI_MAX_TOKENS
    """The maximum number of tokens to use."""

    stream: bool = DEFAULT_OPENAI_STREAM
    """Whether to stream the response."""

    temperature: float | NotGiven = NOT_GIVEN
    """The temperature to use."""

    use_mock: bool = DEFAULT_OPENAI_USE_MOCK
    """Whether to use a mock response."""

    timeout: float | None | NotGiven = NOT_GIVEN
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


@dataclass
class OpenAIModel(BaseAIModel[OpenAIModelConfig, OpenAI]):
    """OpenAI model."""

    config: OpenAIModelConfig
    """The configuration for the OpenAI model."""

    client: OpenAI
    """The OpenAI client."""

    api_key_env_variable: str = "OPENAI_API_KEY"
    """The environment variable that contains the API key."""

    def __init__(
        self,
        config: OpenAIModelConfig | None = None,
        client: OpenAI | None = None,
        *,
        api_key: str | None = None,
        model_name: str | None = None,
    ) -> None:
        """Initialize the OpenAI model.

        Args:
            config: The configuration for the OpenAI model. Any values not
                provided will be set to [`OpenAIModelConfig`
                ][conatus.models.open_ai.OpenAIModelConfig] defaults.
            client: The client to use. If not provided, a new client will be
                created.
            api_key: The API key to use. If not provided, it will be read from
                the `OPENAI_API_KEY` environment variable. If `client` is
                provided, `api_key` will be ignored.
            model_name: The name of the model to use. If not provided, it will
                be set to the default model name.
        """
        super().__init__(
            config=config, initialize_default_client_if_not_provided=False
        )
        self.config.model_name = model_name or self.config.model_name
        self.client = client or self._get_client(api_key)

    def _get_client(
        self,
        api_key: str | None,
    ) -> OpenAI:
        """Get the OpenAI client.

        Args:
            api_key: The API key to use.

        Returns:
            The OpenAI client.
        """
        logger.info("Initializing OpenAI model: %s", self.config.model_name)
        return OpenAI(
            api_key=None
            if self.config.use_mock
            else (api_key or self.get_api_key())
        )

    @override
    def default_config(self) -> OpenAIModelConfig:
        """Return the default configuration for the model."""
        return OpenAIModelConfig()

    @override
    def reconcile_config(
        self,
        default_config: OpenAIModelConfig,
        user_provided_config: OpenAIModelConfig | ModelConfig | None,
    ) -> OpenAIModelConfig:
        """Reconcile the configuration."""
        return super().reconcile_config(
            default_config,
            cast("OpenAIModelConfig | None", user_provided_config),
        )

    @override
    def call(
        self,
        prompt: AIPrompt,
        config: ModelConfig | None = None,
        **kwargs: Any,  # pyright: ignore[reportExplicitAny, reportAny]
    ) -> AIResponse:
        """Call the OpenAI model using the standardized prompt and response.

        Args:
            prompt: The prompt to send to the OpenAI model.
            config: The configuration to use for the OpenAI model.
            **kwargs: Additional arguments to pass to the OpenAI model.

        Returns:
            The response from the OpenAI model.
        """
        config = self.reconcile_config(self.config, config)
        messages = self._ai_prompt_messages_to_openai_messages(prompt.messages)
        tools = self._ai_prompt_tools_to_openai_tools(prompt.tools)
        raw_response = (
            self.client.chat.completions.create(
                messages=messages,
                model=config.model_name,
                tools=tools or NOT_GIVEN,
            )
            if not config.use_mock
            else MockChatCompletion("hi, how are you?")
        )
        return self._openai_response_to_ai_response(raw_response, prompt)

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
    ) -> Iterable[ChatCompletionToolParam] | None:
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

    # HELPER METHODS TO CONVERT OPENAI RESPONSE TO OUR STANDARDIZED AIRESPONSE

    @staticmethod
    def _openai_finish_reason_to_finish_reason(
        finish_reason: Literal[
            "stop", "length", "tool_calls", "content_filter", "function_call"
        ],
    ) -> FinishReasons:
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
        return mapping[finish_reason]

    def _openai_response_to_ai_response(
        self, raw_response: ChatCompletion, prompt: AIPrompt
    ) -> AIResponse:
        """Convert an OpenAI response to an AIResponse.

        Args:
            raw_response: The OpenAI response to convert.
            prompt: The prompt that was used to generate the response.

        Returns:
            The AIResponse.
        """
        return AIResponse(
            messages_sent=prompt.messages,
            message_received=(
                self._openai_assistant_message_to_assistant_ai_message(
                    raw_response.choices[0].message
                )
            ),
            finish_reason=self._openai_finish_reason_to_finish_reason(
                raw_response.choices[0].finish_reason
            ),
            usage=self._openai_usage_to_completion_usage(raw_response.usage),
        )

    @staticmethod
    def _openai_usage_to_completion_usage(
        usage: OpenAICompletionUsage | None,
    ) -> CompletionUsage:
        """Convert an OpenAI usage to a CompletionUsage.

        We default to 0 if the usage is None.

        Args:
            usage: The OpenAI usage to convert to a CompletionUsage.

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
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            extra_fields=extra_fields,
        )

    @staticmethod
    def _openai_assistant_message_to_assistant_ai_message(
        raw_assistant_message: ChatCompletionMessage,
    ) -> AssistantAIMessage:
        """Convert an OpenAI assistant message to an AssistantAIMessage.

        Args:
            raw_assistant_message: The OpenAI assistant message to convert.

        Returns:
            The AssistantAIMessage.
        """
        all_content_parts: list[AssistantAIMessageContentPart] = []
        # Add text content if present
        all_content_parts.append(
            AssistantAIMessageContentTextPart(
                text=raw_assistant_message.content or "",
                type="text",
            )
        )
        if (
            raw_assistant_message.tool_calls
            and len(raw_assistant_message.tool_calls) > 0
        ):
            all_content_parts.extend(
                [
                    AssistantAIMessageContentToolCallPart(
                        tool_call=AIToolCall(
                            id=tool_call.id,
                            name=tool_call.function.name,
                            returned_arguments=tool_call.function.arguments,
                            type="function",
                        ),
                        type="tool_call",
                    )
                    for tool_call in raw_assistant_message.tool_calls
                ]
            )
        return AssistantAIMessage(
            content=all_content_parts,
            refusal=raw_assistant_message.refusal,
            role="assistant",
        )


class MockChatCompletion(ChatCompletion):
    """Mock OpenAI chat completion."""

    choices: list[Choice]

    def __init__(self, content: str) -> None:
        """Initialize the mock chat completion.

        Args:
            content: The content of the mock chat completion.
        """
        unix_timestamp = int(time.time())
        choices = [
            Choice(
                finish_reason="stop",
                index=0,
                message=ChatCompletionMessage(
                    content=content, role="assistant"
                ),
            )
        ]
        super().__init__(
            choices=choices,
            id="mock_id",
            model="mock_model",
            object="chat.completion",
            created=unix_timestamp,
            usage=OpenAICompletionUsage(
                prompt_tokens=101, completion_tokens=102, total_tokens=203
            ),
        )
