"""Conversion functions for OpenAI responses API."""

from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING, Literal, overload

from openai.types.responses.easy_input_message_param import (
    EasyInputMessageParam,
)
from openai.types.responses.function_tool_param import FunctionToolParam
from openai.types.responses.response import Response
from openai.types.responses.response_computer_tool_call import (
    ActionClick,
    ActionDoubleClick,
    ActionDrag,
    ActionKeypress,
    ActionMove,
    ActionScreenshot,
    ActionScroll,
    ActionType,
    ActionWait,
    ResponseComputerToolCall,
)
from openai.types.responses.response_computer_tool_call_param import (
    Action as ActionParam,
)
from openai.types.responses.response_computer_tool_call_param import (
    ActionClick as ActionClickParam,
)
from openai.types.responses.response_computer_tool_call_param import (
    ActionDoubleClick as ActionDoubleClickParam,
)
from openai.types.responses.response_computer_tool_call_param import (
    ActionDrag as ActionDragParam,
)
from openai.types.responses.response_computer_tool_call_param import (
    ActionKeypress as ActionKeypressParam,
)
from openai.types.responses.response_computer_tool_call_param import (
    ActionMove as ActionMoveParam,
)
from openai.types.responses.response_computer_tool_call_param import (
    ActionScreenshot as ActionScreenshotParam,
)
from openai.types.responses.response_computer_tool_call_param import (
    ActionScroll as ActionScrollParam,
)
from openai.types.responses.response_computer_tool_call_param import (
    ActionType as ActionTypeParam,
)
from openai.types.responses.response_computer_tool_call_param import (
    ActionWait as ActionWaitParam,
)
from openai.types.responses.response_computer_tool_call_param import (
    ResponseComputerToolCallParam,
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
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentReasoningPart,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    IncompleteAssistantAIMessageContentPart,
    IncompleteAssistantAIMessageContentReasoningPart,
    IncompleteAssistantAIMessageContentRefusalPart,
    IncompleteAssistantAIMessageContentTextPart,
    IncompleteAssistantAIMessageContentToolCallPart,
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AIMessage,
    AssistantAIMessage,
    DeveloperAIMessage,
    IncompleteAssistantAIMessage,
    SystemAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, AIToolSpecification
from conatus.models.inputs_outputs.response import (
    AIResponse,
    FinishReasons,
    IncompleteAIResponse,
)
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
    ComputerUseAction,
    CUBackClick,
    CUDrag,
    CUForwardClick,
    CUKeypress,
    CUKeypressHold,
    CULeftMouseClick,
    CULeftMouseDoubleClick,
    CULeftMouseDown,
    CULeftMouseTripleClick,
    CULeftMouseUp,
    CUMiddleClick,
    CUMove,
    CURightClick,
    CUScreenshot,
    CUScroll,
    CUType,
    CUWait,
    IncompleteAIToolCall,
)
from conatus.models.inputs_outputs.usage import CompletionUsage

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
    def computer_tool_call_to_openai_computer_tool_call(  # noqa: C901, PLR0912
        tool_call: ComputerUseAction,
        uid: str | None,
    ) -> ResponseComputerToolCallParam | None:
        """Convert a ComputerUseAction to an OpenAI computer tool call.

        Note that not all ComputerUseActions can be converted to an OpenAI
        computer tool call. Most of the time, this will not matter, since
        we convert the ComputerUseAction to an OpenAI computer tool call
        and vice versa. But if you want to convert computer use actions from
        Anthropic to OpenAI, some stuff might be lost in translation.

        Args:
            tool_call: The ComputerUseAction to convert.
            uid: The ID of the tool call.

        Returns:
            The OpenAI computer tool call.
        """
        action: ActionParam
        match tool_call:
            case CULeftMouseDown():
                return None
            case CULeftMouseUp():
                return None
            case CULeftMouseTripleClick():
                return None
            case CULeftMouseClick():
                x, y = tool_call.xy or (0, 0)
                action = ActionClickParam(
                    button="left",
                    type="click",
                    x=x,
                    y=y,
                )
            case CULeftMouseDoubleClick():
                x, y = tool_call.xy or (0, 0)
                action = ActionDoubleClickParam(
                    type="double_click",
                    x=x,
                    y=y,
                )
            case CURightClick():
                x, y = tool_call.xy or (0, 0)
                action = ActionClickParam(
                    button="right",
                    type="click",
                    x=x,
                    y=y,
                )
            case CUMiddleClick():
                x, y = tool_call.xy or (0, 0)
                action = ActionClickParam(
                    button="wheel",
                    type="click",
                    x=x,
                    y=y,
                )
            case CUBackClick():
                x, y = tool_call.xy or (0, 0)
                action = ActionClickParam(
                    button="back",
                    type="click",
                    x=x,
                    y=y,
                )
            case CUForwardClick():
                x, y = tool_call.xy or (0, 0)
                action = ActionClickParam(
                    button="forward",
                    type="click",
                    x=x,
                    y=y,
                )
            case CUDrag():
                action = ActionDragParam(
                    path=[{"x": xy[0], "y": xy[1]} for xy in tool_call.xy],
                    type="drag",
                )
            case CUKeypress() | CUKeypressHold():
                action = ActionKeypressParam(
                    keys=tool_call.keys,
                    type="keypress",
                )
            case CUMove():
                action = ActionMoveParam(
                    x=tool_call.xy[0],
                    y=tool_call.xy[1],
                    type="move",
                )
            case CUScreenshot():
                action = ActionScreenshotParam(
                    type="screenshot",
                )
            case CUScroll():
                start_xy = tool_call.start_xy or (0, 0)
                distance_xy = tool_call.distance_xy or (0, 0)
                action = ActionScrollParam(
                    x=start_xy[0],
                    y=start_xy[1],
                    scroll_x=distance_xy[0],
                    scroll_y=distance_xy[1],
                    type="scroll",
                )
            case CUType():
                action = ActionTypeParam(
                    text=tool_call.text,
                    type="type",
                )
            case CUWait():
                action = ActionWaitParam(
                    type="wait",
                )

        return ResponseComputerToolCallParam(
            id=uid or "",
            call_id=tool_call.call_id or "",
            action=action,
            pending_safety_checks=[],
            status="completed",
            type="computer_call",
        )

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
        self_ = OpenAIResponseConverters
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
                case AssistantAIMessageContentToolCallPart():  # pragma: no branch # noqa: E501
                    if isinstance(content_part.tool_call, AIToolCall):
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
                    else:
                        oai_computer_tool_call = self_.computer_tool_call_to_openai_computer_tool_call(  # noqa: E501
                            content_part.tool_call,
                            content_part.uid,
                        )
                        if oai_computer_tool_call is not None:
                            list_of_inputs.append(oai_computer_tool_call)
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
    def openai_computer_tool_click_to_computer_use_action(
        action: ActionClick,
    ) -> ComputerUseAction:
        """Convert an OpenAI computer tool click to a ComputerUseAction.

        Args:
            action: The OpenAI computer tool click to convert.

        Returns:
            The ComputerUseAction.
        """
        match action.button:
            case "left":
                return CULeftMouseClick(xy=(action.x, action.y))
            case "right":
                return CURightClick(xy=(action.x, action.y))
            case "wheel":
                return CUMiddleClick(xy=(action.x, action.y))
            case "back":
                return CUBackClick(xy=(action.x, action.y))
            case "forward":
                return CUForwardClick(xy=(action.x, action.y))

    @staticmethod
    def openai_computer_tool_call_to_computer_tool_call(  # noqa: PLR0911
        oai_computer_tool_call: ResponseComputerToolCall,
    ) -> ComputerUseAction:
        """Convert an OpenAI computer tool call to a ComputerUseAction.

        Args:
            oai_computer_tool_call: The OpenAI computer tool call to convert.

        Returns:
            The ComputerUseAction.
        """
        self_ = OpenAIResponseConverters
        action = oai_computer_tool_call.action
        match action:
            case ActionClick():
                return self_.openai_computer_tool_click_to_computer_use_action(
                    action
                )
            case ActionDoubleClick():
                return CULeftMouseDoubleClick(xy=(action.x, action.y))
            case ActionDrag():
                return CUDrag(
                    xy=[(segment.x, segment.y) for segment in action.path]
                )
            case ActionKeypress():
                return CUKeypress(keys=action.keys)
            case ActionMove():
                return CUMove(xy=(action.x, action.y))
            case ActionScreenshot():
                return CUScreenshot()
            case ActionScroll():
                return CUScroll(
                    start_xy=(action.x, action.y),
                    distance_xy=(action.scroll_x, action.scroll_y),
                )
            case ActionType():
                return CUType(text=action.text)
            case ActionWait():
                return CUWait()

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
                return [
                    AssistantAIMessageContentToolCallPart(
                        tool_call=self_.openai_computer_tool_call_to_computer_tool_call(
                            oai_output_item
                        ),
                        uid=oai_output_item.id,
                    )
                ]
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
        if len(message_received.tool_call_content_parts_local_execution) > 0:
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
