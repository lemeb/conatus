"""Conversion functions for OpenAI responses API."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING, Literal, overload

from openai.types import responses as rt
from openai.types.responses import response_computer_tool_call as oai_cu_action
from openai.types.responses import (
    response_computer_tool_call_param as oai_cu_param,
)
from openai.types.responses.response_format_text_json_schema_config_param import (  # noqa: E501
    ResponseFormatTextJSONSchemaConfigParam,
)
from openai.types.responses.response_output_item import (
    ImageGenerationCall,
    LocalShellCall,
    McpApprovalRequest,
    McpCall,
    McpListTools,
)
from openai.types.responses.response_text_config_param import (
    ResponseTextConfigParam,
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
    IncompleteAssistantAIMessageContentReasoningPart,
    IncompleteAssistantAIMessageContentRefusalPart,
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
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
    ComputerUseAction,
    ComputerUseConfig,
    ComputerUseEnvironment,
    CUBackClick,
    CUCursorPosition,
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
from conatus_common.logger import logger

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (
        TypedDict,  # pyright: ignore[reportUnreachable]
    )

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from openai.types.responses.response import Response
    from openai.types.responses.response_input_message_content_list_param import (  # noqa: E501
        ResponseInputContentParam,
    )
    from pydantic import TypeAdapter

    from conatus.models.inputs_outputs.prompt import AIPrompt, OutputSchemaType
    from conatus_common._types import ParamType
    from conatus_common.runtime_protocols import RuntimeVariable

# To avoid long lines
screenshot_param = rt.response_computer_tool_call_output_screenshot_param
ResponseComputerToolCallOutputScreenshotParam = (
    screenshot_param.ResponseComputerToolCallOutputScreenshotParam
)


class OpenAIResponseConverters:
    """Conversion functions for OpenAI responses API."""

    ###########################################################################
    # SYSTEM MESSAGE -> OPENAI FORMAT
    ###########################################################################

    @staticmethod
    def system_message_to_openai_message(
        message: SystemAIMessage,
        model_name: str | None = None,
    ) -> rt.EasyInputMessageParam:
        """Convert a SystemAIMessage to an OpenAI message.

        Args:
            message: The SystemAIMessage to convert.
            model_name: The model name of the message.

        Returns:
            The OpenAI message.
        """
        return rt.EasyInputMessageParam(
            content=message.content,
            role=(
                "developer"
                if str(model_name).startswith("o")
                or str(model_name) == "computer-use-preview"
                else "system"
            ),
            type="message",
        )

    ###########################################################################
    # AI PROMPT -> OPENAI FORMAT
    ###########################################################################

    @staticmethod
    def ai_prompt_messages_to_openai_messages(
        messages: Iterable[ConversationAIMessage],
    ) -> rt.ResponseInputParam:
        """Convert an AI prompt messages to OpenAI messages.

        Args:
            messages: The AI prompt messages to convert.

        Returns:
            The OpenAI messages.
        """
        list_of_inputs: list[rt.ResponseInputItemParam] = []
        for message in messages:
            list_of_inputs.extend(
                OpenAIResponseConverters.ai_message_to_openai_message(message)
            )
        return list_of_inputs

    @staticmethod
    def ai_message_to_openai_message(
        message: ConversationAIMessage,
    ) -> Sequence[rt.ResponseInputItemParam]:
        """Convert an AI message to an OpenAI message.

        Args:
            message: The AI message to convert.

        Returns:
            The OpenAI message.
        """
        self_ = OpenAIResponseConverters
        match message:
            case AssistantAIMessage():
                return self_.assistant_message_to_openai_message(message)
            case UserAIMessage():
                return [self_.user_message_to_openai_message(message)]
            case ToolResponseAIMessage():  # pragma: no branch
                return self_.tool_response_message_to_openai_message(message)

    @staticmethod
    def assistant_message_to_openai_message(
        message: AssistantAIMessage,
    ) -> list[rt.ResponseInputItemParam]:
        """Convert an AssistantAIMessage to an OpenAI message.

        Args:
            message: The AssistantAIMessage to convert.

        Returns:
            The OpenAI message.
        """
        self_ = OpenAIResponseConverters
        list_of_inputs: list[rt.ResponseInputItemParam] = []
        for content_part in message.content:
            match content_part:
                case AssistantAIMessageContentTextPart():
                    list_of_inputs.append(
                        rt.ResponseOutputMessageParam(
                            content=[
                                rt.ResponseOutputTextParam(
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
                        rt.ResponseOutputMessageParam(
                            content=[
                                rt.ResponseOutputRefusalParam(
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
                        rt.ResponseReasoningItemParam(
                            summary=[
                                rt.response_reasoning_item_param.Summary(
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
                            rt.response_function_tool_call_param.ResponseFunctionToolCallParam(
                                call_id=content_part.tool_call.call_id or "",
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
                        if (
                            oai_computer_tool_call is not None
                        ):  # pragma: no branch
                            list_of_inputs.append(oai_computer_tool_call)
        return list_of_inputs

    @staticmethod
    def user_message_to_openai_message(
        message: UserAIMessage,
    ) -> rt.EasyInputMessageParam:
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
                        rt.ResponseInputTextParam(
                            text=content_part.text, type="input_text"
                        )
                    )
                case UserAIMessageContentImagePart():
                    prepend = (
                        "data:image/jpeg;base64,"
                        if content_part.is_base64
                        else ""
                    )
                    content_list.append(
                        rt.ResponseInputImageParam(
                            image_url=prepend + content_part.image_data,
                            type="input_image",
                            detail=content_part.detail or "auto",
                        )
                    )
                case str():  # pragma: no branch
                    content_list.append(
                        rt.ResponseInputTextParam(
                            text=content_part, type="input_text"
                        )
                    )
        return rt.EasyInputMessageParam(
            content=content_list,
            role="user",
            type="message",
        )

    @staticmethod
    def tool_response_message_to_openai_message(
        message: ToolResponseAIMessage,
    ) -> list[
        rt.response_input_param.FunctionCallOutput
        | rt.response_input_param.ComputerCallOutput
    ]:
        """Convert a ToolResponseAIMessage to an OpenAI message.

        Args:
            message: The ToolResponseAIMessage to convert.

        Returns:
            The OpenAI message.
        """
        maybe_computer_use_output = message.content.get(
            "computer_use_output", ""
        )
        return [
            rt.response_input_param.FunctionCallOutput(
                call_id=message.tool_call_id or "",
                output=message.content_as_string,
                type="function_call_output",
                status="completed",
            )
            if not message.for_computer_use
            else rt.response_input_param.ComputerCallOutput(
                call_id=message.tool_call_id or "",
                output=ResponseComputerToolCallOutputScreenshotParam(
                    type="computer_screenshot",
                    image_url=f"data:image/jpeg;base64,{maybe_computer_use_output}",
                ),
                type="computer_call_output",
                status="completed",
            )
        ]

    @staticmethod
    def computer_tool_call_to_openai_computer_tool_call(  # noqa: C901, PLR0912
        tool_call: ComputerUseAction,
        uid: str | None,
    ) -> rt.ResponseComputerToolCallParam | None:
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
        action: oai_cu_param.Action
        match tool_call:
            case CULeftMouseDown():
                return None
            case CULeftMouseUp():
                return None
            case CULeftMouseTripleClick():
                return None
            case CUCursorPosition():
                return None
            case CULeftMouseClick():
                x, y = tool_call.xy or (0, 0)
                action = oai_cu_param.ActionClick(
                    button="left", type="click", x=x, y=y
                )
            case CULeftMouseDoubleClick():
                x, y = tool_call.xy or (0, 0)
                action = oai_cu_param.ActionDoubleClick(
                    type="double_click", x=x, y=y
                )
            case CURightClick():
                x, y = tool_call.xy or (0, 0)
                action = oai_cu_param.ActionClick(
                    button="right", type="click", x=x, y=y
                )
            case CUMiddleClick():
                x, y = tool_call.xy or (0, 0)
                action = oai_cu_param.ActionClick(
                    button="wheel", type="click", x=x, y=y
                )
            case CUBackClick():
                x, y = tool_call.xy or (0, 0)
                action = oai_cu_param.ActionClick(
                    button="back", type="click", x=x, y=y
                )
            case CUForwardClick():
                x, y = tool_call.xy or (0, 0)
                action = oai_cu_param.ActionClick(
                    button="forward", type="click", x=x, y=y
                )
            case CUDrag():
                action = oai_cu_param.ActionDrag(
                    path=[{"x": xy[0], "y": xy[1]} for xy in tool_call.xy],
                    type="drag",
                )
            case CUKeypress() | CUKeypressHold():
                action = oai_cu_param.ActionKeypress(
                    keys=tool_call.keys, type="keypress"
                )
            case CUMove():
                action = oai_cu_param.ActionMove(
                    x=tool_call.xy[0], y=tool_call.xy[1], type="move"
                )
            case CUScreenshot():
                action = oai_cu_param.ActionScreenshot(
                    type="screenshot",
                )
            case CUScroll():
                start_xy = tool_call.start_xy or (0, 0)
                distance_xy = tool_call.distance_xy or (0, 0)
                action = oai_cu_param.ActionScroll(
                    x=start_xy[0],
                    y=start_xy[1],
                    scroll_x=distance_xy[0],
                    scroll_y=distance_xy[1],
                    type="scroll",
                )
            case CUType():
                action = oai_cu_param.ActionType(
                    text=tool_call.text,
                    type="type",
                )
            case CUWait():  # pragma: no branch
                action = oai_cu_param.ActionWait(
                    type="wait",
                )

        return oai_cu_param.ResponseComputerToolCallParam(
            id=uid or "",
            call_id=tool_call.call_id or "",
            action=action,
            pending_safety_checks=[],
            status="completed",
            type="computer_call",
        )

    class AccidentalComputerCallError(Exception):
        """Raised when OpenAI sends a computer call in `ResponseOutputMessage`.

        This is a bug in OpenAI's API, and they will fix it at some point.
        """

    ###########################################################################
    # TOOLS -> OPENAI FORMAT
    ###########################################################################

    @staticmethod
    def ai_prompt_tools_to_openai_tools(
        prompt: AIPrompt,
    ) -> list[rt.ToolParam] | None:
        """Convert an AI prompt tools to OpenAI tools.

        Args:
            prompt: The AI prompt to convert.

        Returns:
            The OpenAI tools.
        """
        if prompt.tools is None:
            return None
        function_tools: list[rt.ToolParam] = []
        for tool in prompt.tools:
            function_def = generate_openai_json_schema(
                json_schema_pydantic_model=tool.json_schema_pydantic_model,
                strict_mode=tool.strict_mode,
            )
            function_tools.append(
                rt.FunctionToolParam(
                    name=function_def["name"],
                    parameters=function_def.get("parameters", {}),
                    strict=function_def.get("strict", False) or False,
                    type="function",
                    description=function_def.get("description", ""),
                )
            )
        if prompt.computer_use_config is not None:
            function_tools.append(
                rt.ComputerToolParam(
                    type="computer_use_preview",
                    environment=prompt.computer_use_config["environment"],
                    display_width=prompt.computer_use_config["display_width"],
                    display_height=prompt.computer_use_config["display_height"],
                )
            )
        return function_tools

    ###########################################################################
    # OUTPUT SCHEMA -> OPENAI FORMAT
    ###########################################################################

    @staticmethod
    def convert_output_schema_to_openai_output_schema(
        output_schema: TypeAdapter[ParamType] | None,
        *,
        strict_mode: bool = True,
    ) -> tuple[ResponseTextConfigParam, bool] | tuple[None, Literal[False]]:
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
        json_schema, conversion_was_necessary = (
            generate_structured_output_openai_json_schema(
                output_schema, strict_mode=strict_mode
            )
        )
        return (
            ResponseTextConfigParam(
                format=ResponseFormatTextJSONSchemaConfigParam(
                    type="json_schema",
                    **json_schema,
                ),
            ),
            conversion_was_necessary,
        )

    ###########################################################################
    # OPENAI -> AI RESPONSE
    ###########################################################################

    @overload
    @staticmethod
    def openai_response_to_ai_response(
        raw_response: Response,
        prompt: AIPrompt[OutputSchemaType],
        model_name: str | None = None,
        *,
        return_incomplete: Literal[True],
        output_schema_was_converted_to_item_object: bool = False,
    ) -> IncompleteAIResponse[OutputSchemaType]: ...

    @overload
    @staticmethod
    def openai_response_to_ai_response(
        raw_response: Response,
        prompt: AIPrompt[OutputSchemaType],
        model_name: str | None = None,
        *,
        return_incomplete: Literal[False],
        output_schema_was_converted_to_item_object: bool = False,
    ) -> AIResponse[OutputSchemaType]: ...

    @staticmethod
    def openai_response_to_ai_response(
        raw_response: Response,
        prompt: AIPrompt[OutputSchemaType],
        model_name: str | None = None,
        *,
        return_incomplete: bool = False,
        output_schema_was_converted_to_item_object: bool = False,
    ) -> AIResponse[OutputSchemaType] | IncompleteAIResponse[OutputSchemaType]:
        """Convert an OpenAI response to an AIResponse.

        Args:
            raw_response: The OpenAI response to convert.
            prompt: The prompt to convert.
            model_name: The model name of the response.
            return_incomplete: Whether to return an
                [`IncompleteAIResponse`][conatus.models.inputs_outputs.response.IncompleteAIResponse]
                instead of an [`AIResponse`
                ][conatus.models.inputs_outputs.response.AIResponse]
            output_schema_was_converted_to_item_object: Whether the output
                schema was converted to an item object. This will only be
                honored if the method returns a [`AIResponse`
                ][conatus.models.inputs_outputs.response.AIResponse].

        Returns:
            The AIResponse or IncompleteAIResponse.
        """
        self_ = OpenAIResponseConverters
        message_received = (
            self_.openai_assistant_message_to_assistant_ai_message(
                raw_response.output,
                prompt.computer_use_config,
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
                prompt=prompt,
                message_received=message_received,
                finish_reason=finish_reason,
                usage=usage,
                uid=raw_response.id,
            )
        return AIResponse(
            prompt=prompt,
            message_received=message_received.complete(),
            finish_reason=finish_reason,
            usage=usage,
            uid=raw_response.id,
            output_schema_was_converted_to_item_object=output_schema_was_converted_to_item_object,
        )

    @staticmethod
    def openai_assistant_message_to_assistant_ai_message(
        oai_response: list[rt.ResponseOutputItem],
        cu_config: ComputerUseConfig | None = None,
    ) -> IncompleteAssistantAIMessage:
        """Convert an OpenAI Response to an IncompleteAssistantAIMessage.

        Args:
            oai_response: The OpenAI response to convert.
            cu_config: The environment in which the action is executed.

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
                    content_part,
                    cu_config,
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
        raw_usage: rt.ResponseUsage | None,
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
            raw_usage.output_tokens_details.reasoning_tokens
            if raw_usage
            else None
        )
        cached_used_tokens = (
            raw_usage.input_tokens_details.cached_tokens if raw_usage else None
        )
        total_tokens = raw_usage.total_tokens if raw_usage else 0
        return CompletionUsage(
            model_name=model_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            cached_used_tokens=cached_used_tokens,
            extra_fields={
                "reasoning_tokens": reasoning_tokens,
            },
            usage_was_never_given=raw_usage is None,
        )

    @staticmethod
    def oai_output_msg_to_assistant_ai_msg_parts(
        oai_output_msg: rt.ResponseOutputMessage,
    ) -> list[IncompleteAssistantAIMessageContentPart]:
        """Convert an OpenAI msg to an IncompleteAssistantAIMessageContentPart.

        Args:
            oai_output_msg: The OpenAI output message to convert.

        Returns:
            The IncompleteAssistantAIMessageContentPart.

        Raises:
            AccidentalComputerCallError: If OpenAI returns a computer call
                in a `ResponseOutputMessage` object. This is a bug in
                OpenAI's API, and they will fix it at some point. Note that
                we're catching this error in other methods, so end users
                shouldn't see this error.
        """
        content_parts: list[IncompleteAssistantAIMessageContentPart] = []
        # NOTE: OpenAI is being nasty here and returning objects they shouldn't
        # be!
        if (
            oai_output_msg.content is None  # pyright: ignore[reportUnnecessaryComparison]
            and oai_output_msg.type == "computer_call"
        ):  # pragma: no cover
            raise OpenAIResponseConverters.AccidentalComputerCallError  # pyright: ignore[reportUnreachable]
        for content_part in oai_output_msg.content:
            match content_part:
                case rt.ResponseOutputText():
                    content_parts.append(
                        IncompleteAssistantAIMessageContentTextPart(
                            text=content_part.text,
                            type="text",
                            uid=oai_output_msg.id,
                        )
                    )
                case rt.ResponseOutputRefusal():  # pragma: no branch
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
        action: oai_cu_action.ActionClick,
        cu_config: ComputerUseConfig,
        call_id: str,
    ) -> ComputerUseAction:
        """Convert an OpenAI computer tool click to a ComputerUseAction.

        Args:
            action: The OpenAI computer tool click to convert.
            cu_config: The environment in which the action is executed.
            call_id: The ID of the tool call.

        Returns:
            The ComputerUseAction.
        """

        # Little hack for type hinting
        class Kwargs(TypedDict):
            environment_variable: RuntimeVariable
            environment: ComputerUseEnvironment
            call_id: str

        kwargs: Kwargs = {
            "environment_variable": cu_config["environment_variable"],
            "environment": cu_config["environment"],
            "call_id": call_id,
        }
        match action.button:
            case "left":
                return CULeftMouseClick(xy=(action.x, action.y), **kwargs)
            case "right":
                return CURightClick(xy=(action.x, action.y), **kwargs)
            case "wheel":
                return CUMiddleClick(xy=(action.x, action.y), **kwargs)
            case "back":
                return CUBackClick(xy=(action.x, action.y), **kwargs)
            case "forward":  # pragma: no branch
                return CUForwardClick(xy=(action.x, action.y), **kwargs)

    @staticmethod
    def openai_computer_tool_call_to_computer_tool_call(  # noqa: PLR0911
        oai_computer_tool_call: rt.ResponseComputerToolCall,
        cu_config: ComputerUseConfig,
        call_id: str,
    ) -> ComputerUseAction:
        """Convert an OpenAI computer tool call to a ComputerUseAction.

        Args:
            oai_computer_tool_call: The OpenAI computer tool call to convert.
            cu_config: The environment in which the action is executed.
            call_id: The ID of the tool call.

        Returns:
            The ComputerUseAction.
        """

        # Little hack for type hinting
        class Kwargs(TypedDict):
            environment_variable: RuntimeVariable
            environment: ComputerUseEnvironment
            call_id: str

        kwargs: Kwargs = {
            "environment_variable": cu_config["environment_variable"],
            "environment": cu_config["environment"],
            "call_id": call_id,
        }
        self_ = OpenAIResponseConverters
        action = oai_computer_tool_call.action
        match action:
            case oai_cu_action.ActionClick():
                return self_.openai_computer_tool_click_to_computer_use_action(
                    action,
                    cu_config,
                    call_id,
                )
            case oai_cu_action.ActionDoubleClick():
                return CULeftMouseDoubleClick(xy=(action.x, action.y), **kwargs)
            case oai_cu_action.ActionDrag():
                return CUDrag(
                    xy=[(segment.x, segment.y) for segment in action.path],
                    **kwargs,
                )
            case oai_cu_action.ActionKeypress():
                return CUKeypress(keys=action.keys, **kwargs)
            case oai_cu_action.ActionMove():
                return CUMove(xy=(action.x, action.y), **kwargs)
            case oai_cu_action.ActionScreenshot():
                return CUScreenshot(**kwargs)
            case oai_cu_action.ActionScroll():
                return CUScroll(
                    start_xy=(action.x, action.y),
                    distance_xy=(action.scroll_x, action.scroll_y),
                    **kwargs,
                )
            case oai_cu_action.ActionType():
                return CUType(text=action.text, **kwargs)
            case oai_cu_action.ActionWait():  # pragma: no branch
                return CUWait(**kwargs)

    @staticmethod
    def openai_response_output_item_to_assistant_ai_msg_parts(  # noqa: PLR0911
        oai_output_item: rt.ResponseOutputItem,
        cu_config: ComputerUseConfig | None = None,
    ) -> Sequence[
        IncompleteAssistantAIMessageContentPart
        | AssistantAIMessageContentToolCallPart
    ]:
        """Convert an OpenAI output item to an incomplete content part.

        Note that we're returning a list, because one OpenAI output item
        can be converted to multiple content parts (e.g. text and refusal)

        Args:
            oai_output_item: The OpenAI output item to convert.
            cu_config: The environment in which the action is executed.

        Returns:
            The IncompleteAssistantAIMessageContentPart list

        Raises:
            ValueError: If no Computer Use environment is provided, but
                a computer use output item is nevertheless encountered.
        """
        self_ = OpenAIResponseConverters
        match oai_output_item:
            case rt.ResponseOutputMessage():
                try:
                    return self_.oai_output_msg_to_assistant_ai_msg_parts(
                        oai_output_item
                    )
                except (
                    OpenAIResponseConverters.AccidentalComputerCallError
                ):  # pragma: no cover
                    logger.warning(
                        "OpenAI returned a computer call in a "
                        "`ResponseOutputMessage` object. This means that the "
                        "model is returning an empty `ResponseOutputMessage` "
                        "object, which is a bug in OpenAI's API. We're "
                        "ignoring it."
                    )
                    return []
            case rt.ResponseFunctionToolCall():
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
            case rt.ResponseFunctionWebSearch():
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
            case rt.ResponseComputerToolCall():
                if cu_config is None:
                    msg = (
                        "Environment is required to execute computer tool calls"
                    )
                    raise ValueError(msg)
                return [
                    AssistantAIMessageContentToolCallPart(
                        tool_call=self_.openai_computer_tool_call_to_computer_tool_call(
                            oai_output_item,
                            cu_config,
                            call_id=oai_output_item.call_id,
                        ),
                        uid=oai_output_item.id,
                    )
                ]
            case rt.ResponseReasoningItem():  # pragma: no branch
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
            case (
                ImageGenerationCall()
                | rt.ResponseFileSearchToolCall()
                | rt.ResponseCodeInterpreterToolCall()
                | LocalShellCall()
                | McpCall()
                | McpListTools()
                | McpApprovalRequest()
            ):  # pragma: no branch
                pass

        return []

    ###########################################################################
    # CHUNK -> INCOMPLETE AI RESPONSE
    ###########################################################################

    @staticmethod
    def openai_chunk_to_ai_response(
        chunk: rt.ResponseStreamEvent,
        prompt: AIPrompt[OutputSchemaType],
        *,
        model_name: str | None = None,
        cu_config: ComputerUseConfig | None = None,
    ) -> IncompleteAIResponse[OutputSchemaType] | None:
        """Convert an OpenAI chunk to an AIResponse.

        Args:
            chunk: The OpenAI chunk to convert.
            prompt: The prompt to convert.
            model_name: The model name of the response.
            cu_config: The environment in which the action is executed.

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
            case rt.ResponseCreatedEvent() | rt.ResponseInProgressEvent():
                return self_.openai_response_to_ai_response(
                    chunk.response,
                    prompt,
                    model_name,
                    return_incomplete=True,
                )
            case rt.ResponseOutputItemAddedEvent():
                content_parts = (
                    self_.openai_response_output_item_to_assistant_ai_msg_parts(
                        chunk.item,
                        cu_config,
                    )
                )
                if len(content_parts) > 0:
                    content_part = content_parts[0]
                else:
                    content_part = None
            case rt.ResponseFunctionCallArgumentsDeltaEvent():
                content_part = IncompleteAssistantAIMessageContentToolCallPart(
                    tool_call=IncompleteAIToolCall(
                        call_id=chunk.item_id,
                        returned_arguments=chunk.delta,
                        type="function",
                    ),
                    type="tool_call",
                    uid=chunk.item_id,
                )
            case rt.ResponseTextDeltaEvent():
                content_part = IncompleteAssistantAIMessageContentTextPart(
                    text=chunk.delta,
                    type="text",
                    uid=chunk.item_id,
                )
            case rt.ResponseReasoningSummaryTextDeltaEvent():
                content_part = IncompleteAssistantAIMessageContentReasoningPart(
                    reasoning=chunk.delta,
                    type="reasoning",
                    uid=chunk.item_id,
                    index=chunk.output_index,
                )
            case _:  # pragma: no branch
                return None
        return IncompleteAIResponse(
            prompt=prompt,
            message_received=IncompleteAssistantAIMessage(
                content=[content_part] if content_part else [],
                role="assistant",
            ),
            finish_reason=None,
            usage=None,
        )
