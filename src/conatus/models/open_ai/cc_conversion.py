"""Conversion functions for OpenAI's ChatCompletion API."""

from __future__ import annotations

from typing import TYPE_CHECKING, Literal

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
from openai.types.chat.chat_completion_content_part_image_param import ImageURL
from openai.types.chat.chat_completion_message_tool_call_param import Function
from openai.types.shared_params.response_format_json_schema import (
    ResponseFormatJSONSchema,
)

from conatus.actions.json_schema import (
    generate_openai_json_schema,
    generate_structured_output_openai_json_schema,
)
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentReasoningPart,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    IncompleteAssistantAIMessageContentPart,
    IncompleteAssistantAIMessageContentTextPart,
    IncompleteAssistantAIMessageContentToolCallPart,
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AssistantAIMessage,
    ConversationAIMessage,
    IncompleteAssistantAIMessage,
    SystemAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.response import (
    AIResponse,
    FinishReasons,
    IncompleteAIResponse,
)
from conatus.models.inputs_outputs.tool_calls import IncompleteAIToolCall
from conatus.models.inputs_outputs.usage import CompletionUsage

if TYPE_CHECKING:
    from collections.abc import Iterable

    from openai.types import CompletionUsage as OpenAICompletionUsage
    from openai.types.chat.chat_completion_assistant_message_param import (
        ContentArrayOfContentPart,
    )
    from openai.types.chat.chat_completion_chunk import (
        ChatCompletionChunk,
        ChoiceDelta,
    )
    from pydantic import TypeAdapter

    from conatus.models.inputs_outputs.prompt import (
        AIPrompt,
        AIToolSpecification,
        OutputSchemaType,
    )
    from conatus_common._types import ParamType


class OpenAIChatCompletionConverters:
    """Conversion functions for OpenAI's ChatCompletion API."""

    ###########################################################################
    # AI PROMPT -> OPENAI FORMAT
    ###########################################################################

    @staticmethod
    def assistant_message_to_openai_assistant_message(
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
                case AssistantAIMessageContentRefusalPart():
                    assistant_msg_content.append(
                        ChatCompletionContentPartRefusalParam(
                            refusal=content_part.refusal,
                            type="refusal",
                        )
                    )
                case AssistantAIMessageContentReasoningPart():
                    assistant_msg_content.append(
                        ChatCompletionContentPartTextParam(
                            text=(
                                f"<thinking>{content_part.reasoning}</thinking>"
                            ),
                            type="text",
                        )
                    )
                # content_part -> AssistantAIMessageContentToolCallPart
                case AssistantAIMessageContentToolCallPart():  # pragma: no branch # noqa: E501
                    tool_calls.append(
                        ChatCompletionMessageToolCallParam(
                            id=content_part.tool_call.call_id or "",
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
    def user_message_to_openai_user_message(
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
                    prepend = (
                        "data:image/jpeg;base64,"
                        if content_part.is_base64
                        else ""
                    )
                    content_parts.append(
                        ChatCompletionContentPartImageParam(
                            image_url=ImageURL(
                                url=prepend + content_part.image_data,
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

    @staticmethod
    def system_message_to_openai_system_message(
        message: SystemAIMessage,
        model_name: str | None = None,
    ) -> ChatCompletionSystemMessageParam | ChatCompletionDeveloperMessageParam:
        """Convert a SystemAIMessage to an OpenAI system message.

        Args:
            message: The SystemAIMessage to convert.
            model_name: The model name.

        Returns:
            The OpenAI system message.
        """
        return (
            ChatCompletionDeveloperMessageParam(
                role="developer",
                content=message.content,
            )
            if str(model_name).startswith("o")
            or str(model_name) == "computer-use-preview"
            else ChatCompletionSystemMessageParam(
                role="system",
                content=message.content,
            )
        )

    @staticmethod
    def ai_message_to_openai_message(
        message: ConversationAIMessage,
    ) -> ChatCompletionMessageParam:
        """Convert an AI message to an OpenAI message.

        Args:
            message: The AI message to convert.

        Returns:
            The OpenAI message.
        """
        # Using this alias to avoid going over 80 characters
        self_ = OpenAIChatCompletionConverters

        match message:
            case ToolResponseAIMessage():
                return ChatCompletionToolMessageParam(
                    role="tool",
                    content=message.content_as_string,
                    # Empty string if no tool call ID
                    # (In general this shouldn't happen unless you)
                    # change AI provider mid-session)
                    tool_call_id=message.tool_call_id or "",
                )
            case AssistantAIMessage():
                return self_.assistant_message_to_openai_assistant_message(
                    message
                )
            case UserAIMessage():  # pragma: no branch
                return self_.user_message_to_openai_user_message(message)

    @staticmethod
    def ai_prompt_messages_to_openai_messages(
        messages: Iterable[ConversationAIMessage],
    ) -> list[ChatCompletionMessageParam]:
        """Convert an AI prompt messages to OpenAI messages.

        Args:
            messages: The AI prompt messages to convert.

        Returns:
            The OpenAI messages.
        """
        openai_messages: list[ChatCompletionMessageParam] = []
        for message in messages:
            converted_message_or_messages = (
                OpenAIChatCompletionConverters.ai_message_to_openai_message(
                    message
                )
            )
            openai_messages.append(converted_message_or_messages)
        return openai_messages

    ###########################################################################
    # AI PROMPT TOOLS -> OPENAI TOOLS
    ###########################################################################

    @staticmethod
    def ai_prompt_tools_to_openai_tools(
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
        chat_tool_params: list[ChatCompletionToolParam] = []
        for tool in tools:
            function_def = generate_openai_json_schema(
                json_schema_pydantic_model=tool.json_schema_pydantic_model,
                strict_mode=tool.strict_mode,
            )
            chat_tool_params.append(
                ChatCompletionToolParam(
                    function={
                        "name": function_def["name"],
                        "description": function_def["description"],
                        "parameters": function_def["parameters"],
                        "strict": function_def["strict"],
                    },
                    type="function",
                )
            )
        return chat_tool_params

    ###########################################################################
    # OUTPUT SCHEMA -> OPENAI FORMAT
    ###########################################################################

    @staticmethod
    def convert_output_schema_to_openai_output_schema(
        output_schema: TypeAdapter[ParamType] | None,
        *,
        strict_mode: bool = True,
    ) -> tuple[ResponseFormatJSONSchema, bool] | tuple[None, Literal[False]]:
        """Convert an output schema to an OpenAI output schema.

        Essentially, it's just creating a "structured output" JSON schema.

        Args:
            output_schema: The output schema to convert.
            strict_mode: Whether to use strict mode.

        Returns:
            If the output schema is not provided, returns None and False.
                Otherwise, returns the OpenAI output schema and a boolean
                indicating whether the schema has been converted from a
                non-object type to an object type.
        """
        if output_schema is None:
            return None, False
        generated_schema, conversion_was_necessary = (
            generate_structured_output_openai_json_schema(
                output_schema,
                strict_mode=strict_mode,
            )
        )
        return ResponseFormatJSONSchema(
            type="json_schema",
            json_schema={
                "name": generated_schema["name"],
                "description": generated_schema["description"],
                "schema": generated_schema["schema"],
                "strict": generated_schema["strict"],
            },
        ), conversion_was_necessary

    ###########################################################################
    # OPENAI -> AI RESPONSE
    ###########################################################################

    @staticmethod
    def openai_response_to_ai_response(
        raw_response: ChatCompletion,
        prompt: AIPrompt[OutputSchemaType],
        model_name: str | None = None,
        *,
        output_schema_was_converted_to_item_object: bool = False,
    ) -> AIResponse[OutputSchemaType]:
        """Convert an OpenAI response to an AIResponse.

        Args:
            raw_response: The OpenAI response to convert.
            prompt: The prompt that was used to generate the response.
            model_name: The model name of the response.
            output_schema_was_converted_to_item_object: Whether the output
                schema was converted to an item object.

        Returns:
            The AIResponse.
        """
        return AIResponse(
            prompt=prompt,
            message_received=(
                OpenAIChatCompletionConverters.openai_assistant_message_to_assistant_ai_message(
                    raw_response.choices[0].message
                )
            ).complete(),
            finish_reason=(
                OpenAIChatCompletionConverters.openai_finish_reason_to_finish_reason(
                    raw_response.choices[0].finish_reason
                )
            ),
            usage=(
                OpenAIChatCompletionConverters.openai_usage_to_completion_usage(
                    raw_response.usage,
                    model_name=model_name,
                )
            ),
            uid=raw_response.id,
            output_schema_was_converted_to_item_object=output_schema_was_converted_to_item_object,
        )

    @staticmethod
    def openai_assistant_message_to_assistant_ai_message(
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
                            call_id=tool_call.id,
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
            content=list(all_content_parts),
            refusal=raw_assistant_message.refusal,
            role="assistant",
        )

    @staticmethod
    def openai_finish_reason_to_finish_reason(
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

    ###########################################################################
    # OPENAI CHUNK -> INCOMPLETE AI RESPONSE
    ###########################################################################

    @staticmethod
    def openai_chunk_to_ai_response(
        chunk: ChatCompletionChunk,
        prompt: AIPrompt[OutputSchemaType],
        model_name: str | None = None,
    ) -> IncompleteAIResponse[OutputSchemaType]:
        """Convert an OpenAI chunk to an IncompleteAIResponse.

        Args:
            chunk: The OpenAI chunk to convert.
            prompt: The prompt that was used to generate the chunk.
            model_name: The model name of the chunk.

        Returns:
            The IncompleteAIResponse.
        """
        return IncompleteAIResponse(
            prompt=prompt,
            message_received=(
                OpenAIChatCompletionConverters.openai_assistant_message_to_assistant_ai_message(
                    chunk.choices[0].delta
                )
                if len(chunk.choices) > 0
                else IncompleteAssistantAIMessage()
            ),
            finish_reason=(
                OpenAIChatCompletionConverters.openai_finish_reason_to_finish_reason(
                    chunk.choices[0].finish_reason
                )
                if len(chunk.choices) > 0
                else None
            ),
            usage=(
                OpenAIChatCompletionConverters.openai_usage_to_completion_usage(
                    chunk.usage,
                    model_name=model_name,
                )
            ),
        )

    ###########################################################################
    # OPENAI USAGE -> COMPLETION USAGE
    ###########################################################################

    @staticmethod
    def openai_usage_to_completion_usage(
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
        extra_fields: dict[str, int | None] | None = None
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

        usage_was_never_given = usage is None

        return CompletionUsage(
            model_name=model_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            cached_used_tokens=(
                extra_fields.get("cached_tokens") if extra_fields else None
            ),
            cached_created_tokens=None,
            extra_fields=extra_fields,
            usage_was_never_given=usage_was_never_given,
        )
