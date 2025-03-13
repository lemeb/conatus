"""Conversion functions for OpenAI responses API."""

from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING, Literal, overload

from openai.types.responses.easy_input_message_param import (
    EasyInputMessageParam,
)
from openai.types.responses.function_tool_param import FunctionToolParam
from openai.types.responses.response import Response
from openai.types.responses.response_computer_tool_call import (
    ResponseComputerToolCall,
)
from openai.types.responses.response_created_event import ResponseCreatedEvent
from openai.types.responses.response_file_search_tool_call import (
    ResponseFileSearchToolCall,
)
from openai.types.responses.response_function_call_arguments_delta_event import (  # noqa: E501
    ResponseFunctionCallArgumentsDeltaEvent,
)
from openai.types.responses.response_function_tool_call import (
    ResponseFunctionToolCall,
)
from openai.types.responses.response_function_tool_call_param import (
    ResponseFunctionToolCallParam,
)
from openai.types.responses.response_function_web_search import (
    ResponseFunctionWebSearch,
)
from openai.types.responses.response_in_progress_event import (
    ResponseInProgressEvent,
)
from openai.types.responses.response_input_image_param import (
    ResponseInputImageParam,
)
from openai.types.responses.response_input_param import (
    FunctionCallOutput,
    ResponseInputItemParam,
    ResponseInputParam,
)
from openai.types.responses.response_input_text_param import (
    ResponseInputTextParam,
)
from openai.types.responses.response_output_item import ResponseOutputItem
from openai.types.responses.response_output_item_added_event import (
    ResponseOutputItemAddedEvent,
)
from openai.types.responses.response_output_message import (
    ResponseOutputMessage,
)
from openai.types.responses.response_output_message_param import (
    ResponseOutputMessageParam,
)
from openai.types.responses.response_output_refusal import ResponseOutputRefusal
from openai.types.responses.response_output_refusal_param import (
    ResponseOutputRefusalParam,
)
from openai.types.responses.response_output_text import ResponseOutputText
from openai.types.responses.response_output_text_param import (
    ResponseOutputTextParam,
)
from openai.types.responses.response_reasoning_item import ResponseReasoningItem
from openai.types.responses.response_reasoning_item_param import (
    ResponseReasoningItemParam,
    Summary,
)
from openai.types.responses.response_stream_event import ResponseStreamEvent
from openai.types.responses.response_text_delta_event import (
    ResponseTextDeltaEvent,
)
from openai.types.responses.response_usage import ResponseUsage

from conatus.actions.json_schema import generate_openai_json_schema
from conatus.models.messages import (
    AIMessage,
    AIPrompt,
    AIResponse,
    AIToolSpecification,
    AssistantAIMessage,
    AssistantAIMessageContentReasoningPart,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    CompletionUsage,
    DeveloperAIMessage,
    FinishReasons,
    IncompleteAIResponse,
    IncompleteAIToolCall,
    IncompleteAssistantAIMessage,
    IncompleteAssistantAIMessageContentPart,
    IncompleteAssistantAIMessageContentReasoningPart,
    IncompleteAssistantAIMessageContentRefusalPart,
    IncompleteAssistantAIMessageContentTextPart,
    IncompleteAssistantAIMessageContentToolCallPart,
    SystemAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)

if TYPE_CHECKING:
    from openai.types.responses.response_input_message_content_list_param import (  # noqa: E501
        ResponseInputContentParam,
    )


class OpenAIResponseConverters:
    """Conversion functions for OpenAI responses API."""

    @staticmethod
    def ai_prompt_messages_to_openai_messages(
        messages: Iterable[AIMessage],
    ) -> ResponseInputParam:
        """Convert an AI prompt messages to OpenAI messages.

        Args:
            messages: The AI prompt messages to convert.

        Returns:
            The OpenAI messages.
        """
        list_of_inputs: list[ResponseInputItemParam] = []
        for message in messages:
            list_of_inputs.extend(
                OpenAIResponseConverters.ai_message_to_openai_message(message)
            )
        return list_of_inputs

    @staticmethod
    def ai_message_to_openai_message(
        message: AIMessage,
    ) -> Sequence[ResponseInputItemParam]:
        """Convert an AI message to an OpenAI message.

        Args:
            message: The AI message to convert.

        Returns:
            The OpenAI message.
        """
        self_ = OpenAIResponseConverters
        match message:
            case DeveloperAIMessage():
                return [
                    EasyInputMessageParam(
                        content=[
                            ResponseInputTextParam(
                                text=message.content,
                                type="input_text",
                            )
                        ],
                        role="developer",
                        type="message",
                    )
                ]
            case SystemAIMessage():
                return [
                    EasyInputMessageParam(
                        content=[
                            ResponseInputTextParam(
                                text=message.content,
                                type="input_text",
                            )
                        ],
                        role="system",
                        type="message",
                    )
                ]
            case AssistantAIMessage():
                return self_.assistant_message_to_openai_message(message)
            case UserAIMessage():
                return [self_.user_message_to_openai_message(message)]
            case ToolResponseAIMessage():  # pragma: no branch
                return self_.tool_response_message_to_openai_message(message)

    @staticmethod
    def tool_response_message_to_openai_message(
        message: ToolResponseAIMessage,
    ) -> list[FunctionCallOutput]:
        """Convert a ToolResponseAIMessage to an OpenAI message.

        Args:
            message: The ToolResponseAIMessage to convert.

        Returns:
            The OpenAI message.
        """
        return [
            FunctionCallOutput(
                call_id=message.tool_call_id or "",
                output=message.content,
                type="function_call_output",
                status="completed",
            )
        ]

    @staticmethod
    def assistant_message_to_openai_message(
        message: AssistantAIMessage,
    ) -> list[ResponseInputItemParam]:
        """Convert an AssistantAIMessage to an OpenAI message.

        Args:
            message: The AssistantAIMessage to convert.

        Returns:
            The OpenAI message.
        """
        list_of_inputs: list[ResponseInputItemParam] = []
        for content_part in message.content:
            match content_part:
                case AssistantAIMessageContentTextPart():
                    list_of_inputs.append(
                        ResponseOutputMessageParam(
                            content=[
                                ResponseOutputTextParam(
                                    text=content_part.text,
                                    type="output_text",
                                    annotations=[],
                                )
                            ],
                            role="assistant",
                            type="message",
                            id=content_part.uid or "",
                            status="completed",
                        )
                    )
                case AssistantAIMessageContentRefusalPart():
                    list_of_inputs.append(
                        ResponseOutputMessageParam(
                            content=[
                                ResponseOutputRefusalParam(
                                    refusal=content_part.refusal,
                                    type="refusal",
                                )
                            ],
                            role="assistant",
                            type="message",
                            id=content_part.uid or "",
                            status="completed",
                        )
                    )
                case AssistantAIMessageContentReasoningPart():
                    list_of_inputs.append(
                        ResponseReasoningItemParam(
                            summary=[
                                Summary(
                                    text=content_part.reasoning,
                                    type="summary_text",
                                )
                            ],
                            id=content_part.uid or "",
                            type="reasoning",
                        )
                    )
                # content_part -> AssistantAIMessageContentToolCallPart
                case _:  # pragma: no branch
                    list_of_inputs.append(
                        ResponseFunctionToolCallParam(
                            call_id=content_part.tool_call.call_id,
                            type="function_call",
                            id=content_part.uid or "",
                            arguments=content_part.tool_call.arguments_as_str,
                            name=content_part.tool_call.name,
                            status="completed",
                        )
                    )
        return list_of_inputs

    @staticmethod
    def user_message_to_openai_message(
        message: UserAIMessage,
    ) -> EasyInputMessageParam:
        """Convert a UserAIMessage to an OpenAI message.

        Args:
            message: The UserAIMessage to convert.

        Returns:
            The OpenAI message.
        """
        content_list: list[ResponseInputContentParam] = []
        message_content_list = (
            [message.content]
            if isinstance(message.content, str)
            else message.content
        )
        for content_part in message_content_list:
            match content_part:
                case UserAIMessageContentTextPart():
                    content_list.append(
                        ResponseInputTextParam(
                            text=content_part.text, type="input_text"
                        )
                    )
                case UserAIMessageContentImagePart():
                    content_list.append(
                        ResponseInputImageParam(
                            image_url=content_part.image_data,
                            type="input_image",
                            detail=content_part.detail or "auto",
                        )
                    )
                case str():  # pragma: no branch
                    content_list.append(
                        ResponseInputTextParam(
                            text=content_part, type="input_text"
                        )
                    )
        return EasyInputMessageParam(
            content=content_list,
            role="user",
            type="message",
        )

    @staticmethod
    def oai_output_msg_to_assistant_ai_msg_parts(
        oai_output_msg: ResponseOutputMessage,
    ) -> list[IncompleteAssistantAIMessageContentPart]:
        """Convert an OpenAI msg to an IncompleteAssistantAIMessageContentPart.

        Args:
            oai_output_msg: The OpenAI output message to convert.

        Returns:
            The IncompleteAssistantAIMessageContentPart.
        """
        content_parts: list[IncompleteAssistantAIMessageContentPart] = []
        for content_part in oai_output_msg.content:
            match content_part:
                case ResponseOutputText():
                    content_parts.append(
                        IncompleteAssistantAIMessageContentTextPart(
                            text=content_part.text,
                            type="text",
                            uid=oai_output_msg.id,
                        )
                    )
                case ResponseOutputRefusal():  # pragma: no branch
                    content_parts.append(
                        IncompleteAssistantAIMessageContentRefusalPart(
                            refusal=content_part.refusal,
                            type="refusal",
                            uid=oai_output_msg.id,
                        )
                    )
        return content_parts

    @staticmethod
    def openai_response_output_item_to_assistant_ai_msg_parts(
        oai_output_item: ResponseOutputItem,
    ) -> Sequence[
        IncompleteAssistantAIMessageContentPart
        | AssistantAIMessageContentToolCallPart
    ]:
        """Convert an OpenAI output item to an incomplete content part.

        Note that we're returning a list, because one OpenAI output item
        can be converted to multiple content parts (e.g. text and refusal)

        Args:
            oai_output_item: The OpenAI output item to convert.

        Returns:
            The IncompleteAssistantAIMessageContentPart list
        """
        self_ = OpenAIResponseConverters
        match oai_output_item:
            case ResponseOutputMessage():
                return self_.oai_output_msg_to_assistant_ai_msg_parts(
                    oai_output_item
                )
            case ResponseFileSearchToolCall():
                pass
            case ResponseFunctionToolCall():
                return [
                    IncompleteAssistantAIMessageContentToolCallPart(
                        tool_call=IncompleteAIToolCall(
                            call_id=oai_output_item.call_id,
                            name=oai_output_item.name,
                            returned_arguments=oai_output_item.arguments,
                        ),
                        uid=oai_output_item.id,
                    )
                ]
            case ResponseFunctionWebSearch():
                return [
                    IncompleteAssistantAIMessageContentToolCallPart(
                        tool_call=IncompleteAIToolCall(
                            call_id=None,
                            name="openai$web_search",
                            returned_arguments=None,
                            requires_local_execution=False,
                        ),
                        uid=oai_output_item.id,
                    )
                ]
            case ResponseComputerToolCall():
                pass
            case ResponseReasoningItem():  # pragma: no branch
                return [
                    IncompleteAssistantAIMessageContentReasoningPart(
                        reasoning=(
                            "\n".join(
                                content.text
                                for content in oai_output_item.summary
                            )
                        ),
                        uid=oai_output_item.id,
                    )
                ]

        return []

    @staticmethod
    def openai_assistant_message_to_assistant_ai_message(
        oai_response: list[ResponseOutputItem],
    ) -> IncompleteAssistantAIMessage:
        """Convert an OpenAI Response to an IncompleteAssistantAIMessage.

        Args:
            oai_response: The OpenAI response to convert.

        Returns:
            The IncompleteAssistantAIMessage.
        """
        self_ = OpenAIResponseConverters
        all_content_parts: list[
            IncompleteAssistantAIMessageContentPart
            | AssistantAIMessageContentToolCallPart
        ] = []
        for content_part in oai_response:
            all_content_parts.extend(
                self_.openai_response_output_item_to_assistant_ai_msg_parts(
                    content_part
                )
            )
        refusal = "\n".join(
            processed_content_part.refusal or ""
            for processed_content_part in all_content_parts
            if isinstance(
                processed_content_part,
                IncompleteAssistantAIMessageContentRefusalPart,
            )
        )
        return IncompleteAssistantAIMessage(
            content=all_content_parts,
            refusal=refusal or None,
            role="assistant",
        )

    @staticmethod
    def openai_finish_reason_to_finish_reason(
        raw_response: Response,
        message_received: AssistantAIMessage | IncompleteAssistantAIMessage,
    ) -> FinishReasons:
        """Convert an OpenAI finish reason to a FinishReasons.

        Args:
            raw_response: The OpenAI response to convert.
            message_received: The assistant message received from the OpenAI
                response.

        Returns:
            The FinishReasons.
        """
        if len(message_received.tool_call_content_parts) > 0:
            return "tool_calls"
        if raw_response.incomplete_details is None:
            return "stop"
        if raw_response.incomplete_details.reason == "max_output_tokens":
            return "length"
        return "content_filter"

    @staticmethod
    def openai_usage_to_completion_usage(
        raw_usage: ResponseUsage | None,
        model_name: str | None = None,
    ) -> CompletionUsage:
        """Convert an OpenAI usage to a CompletionUsage.

        Args:
            raw_usage: The OpenAI usage to convert.
            model_name: The model name of the completion usage.

        Returns:
            The CompletionUsage.
        """
        prompt_tokens = raw_usage.input_tokens if raw_usage else 0
        completion_tokens = raw_usage.output_tokens if raw_usage else 0
        reasoning_tokens = (
            raw_usage.output_tokens_details.reasoning_tokens if raw_usage else 0
        )
        total_tokens = raw_usage.total_tokens if raw_usage else 0
        return CompletionUsage(
            model_name=model_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            extra_fields={
                "reasoning_tokens": reasoning_tokens,
            },
            usage_was_never_given=raw_usage is None,
        )

    @staticmethod
    def openai_chunk_to_ai_response(
        chunk: ResponseStreamEvent,
        prompt: AIPrompt,
        model_name: str | None = None,
    ) -> IncompleteAIResponse | None:
        """Convert an OpenAI chunk to an AIResponse.

        Args:
            chunk: The OpenAI chunk to convert.
            prompt: The prompt to convert.
            model_name: The model name of the response.

        Returns:
            The IncompleteAIResponse or None.
        """
        self_ = OpenAIResponseConverters
        content_part: (
            IncompleteAssistantAIMessageContentPart
            | AssistantAIMessageContentToolCallPart
            | None
        ) = None
        match chunk:
            case ResponseCreatedEvent() | ResponseInProgressEvent():
                return self_.openai_response_to_ai_response(
                    chunk.response,
                    prompt,
                    model_name,
                    return_incomplete=True,
                )
            case ResponseOutputItemAddedEvent():
                content_parts = (
                    self_.openai_response_output_item_to_assistant_ai_msg_parts(
                        chunk.item
                    )
                )
                if len(content_parts) > 0:
                    content_part = content_parts[0]
                else:
                    content_part = None
            case ResponseFunctionCallArgumentsDeltaEvent():
                content_part = IncompleteAssistantAIMessageContentToolCallPart(
                    tool_call=IncompleteAIToolCall(
                        call_id=chunk.item_id,
                        returned_arguments=chunk.delta,
                        type="function",
                    ),
                    type="tool_call",
                    uid=chunk.item_id,
                )
            case ResponseTextDeltaEvent():
                content_part = IncompleteAssistantAIMessageContentTextPart(
                    text=chunk.delta,
                    type="text",
                    uid=chunk.item_id,
                )
            case _:  # pragma: no cover
                return None
        return IncompleteAIResponse(
            messages_sent=prompt.messages,
            message_received=IncompleteAssistantAIMessage(
                content=[content_part] if content_part else [],
                role="assistant",
            ),
            finish_reason=None,
            usage=None,
        )

    @overload
    @staticmethod
    def openai_response_to_ai_response(
        raw_response: Response,
        prompt: AIPrompt,
        model_name: str | None = None,
        *,
        return_incomplete: Literal[True],
    ) -> IncompleteAIResponse: ...

    @overload
    @staticmethod
    def openai_response_to_ai_response(
        raw_response: Response,
        prompt: AIPrompt,
        model_name: str | None = None,
        *,
        return_incomplete: Literal[False],
    ) -> AIResponse: ...

    @staticmethod
    def openai_response_to_ai_response(
        raw_response: Response,
        prompt: AIPrompt,
        model_name: str | None = None,
        *,
        return_incomplete: bool = False,
    ) -> AIResponse | IncompleteAIResponse:
        """Convert an OpenAI response to an AIResponse.

        Args:
            raw_response: The OpenAI response to convert.
            prompt: The prompt to convert.
            model_name: The model name of the response.
            return_incomplete: Whether to return an
                [`IncompleteAIResponse`][conatus.models.messages.IncompleteAIResponse]
                instead of an [`AIResponse`][conatus.models.messages.AIResponse]

        Returns:
            The AIResponse or IncompleteAIResponse.
        """
        self_ = OpenAIResponseConverters
        message_received = (
            self_.openai_assistant_message_to_assistant_ai_message(
                raw_response.output
            )
        )
        finish_reason = self_.openai_finish_reason_to_finish_reason(
            raw_response, message_received
        )
        usage = self_.openai_usage_to_completion_usage(
            raw_response.usage, model_name
        )
        if return_incomplete:
            return IncompleteAIResponse(
                messages_sent=prompt.messages,
                message_received=message_received,
                finish_reason=finish_reason,
                usage=usage,
                uid=raw_response.id,
            )
        return AIResponse(
            messages_sent=prompt.messages,
            message_received=message_received.complete(),
            finish_reason=finish_reason,
            usage=usage,
            uid=raw_response.id,
        )

    @staticmethod
    def ai_prompt_tools_to_openai_tools(
        tools: Iterable[AIToolSpecification] | None,
    ) -> list[FunctionToolParam] | None:
        """Convert an AI prompt tools to OpenAI tools.

        Args:
            tools: The AI prompt tools to convert.

        Returns:
            The OpenAI tools.
        """
        if tools is None:
            return None
        function_tools: list[FunctionToolParam] = []
        for tool in tools:
            function_def = generate_openai_json_schema(
                json_schema_pydantic_model=tool.json_schema_pydantic_model
            )
            function_tools.append(
                FunctionToolParam(
                    name=function_def["name"],
                    parameters=function_def.get("parameters", {}),
                    strict=function_def.get("strict", False) or False,
                    type="function",
                    description=function_def.get("description", ""),
                )
            )
        return function_tools
