"""Conversion functions for Anthropic."""

import sys
from collections.abc import Iterable
from typing import TYPE_CHECKING, Literal

from anthropic.types.beta.beta_base64_image_source_param import (
    BetaBase64ImageSourceParam,
)
from anthropic.types.beta.beta_citations_delta import BetaCitationsDelta
from anthropic.types.beta.beta_content_block import BetaContentBlock
from anthropic.types.beta.beta_image_block_param import BetaImageBlockParam
from anthropic.types.beta.beta_input_json_delta import BetaInputJSONDelta
from anthropic.types.beta.beta_message import BetaMessage
from anthropic.types.beta.beta_message_param import BetaMessageParam
from anthropic.types.beta.beta_raw_content_block_delta import (
    BetaRawContentBlockDelta,
)
from anthropic.types.beta.beta_raw_content_block_delta_event import (
    BetaRawContentBlockDeltaEvent,
)
from anthropic.types.beta.beta_raw_content_block_start_event import (
    BetaRawContentBlockStartEvent,
)
from anthropic.types.beta.beta_raw_content_block_stop_event import (
    BetaRawContentBlockStopEvent,
)
from anthropic.types.beta.beta_raw_message_delta_event import (
    BetaRawMessageDeltaEvent,
)
from anthropic.types.beta.beta_raw_message_start_event import (
    BetaRawMessageStartEvent,
)
from anthropic.types.beta.beta_raw_message_stop_event import (
    BetaRawMessageStopEvent,
)
from anthropic.types.beta.beta_raw_message_stream_event import (
    BetaRawMessageStreamEvent,
)
from anthropic.types.beta.beta_redacted_thinking_block import (
    BetaRedactedThinkingBlock,
)
from anthropic.types.beta.beta_redacted_thinking_block_param import (
    BetaRedactedThinkingBlockParam,
)
from anthropic.types.beta.beta_signature_delta import BetaSignatureDelta
from anthropic.types.beta.beta_text_block import BetaTextBlock
from anthropic.types.beta.beta_text_block_param import BetaTextBlockParam
from anthropic.types.beta.beta_text_delta import BetaTextDelta
from anthropic.types.beta.beta_thinking_block import BetaThinkingBlock
from anthropic.types.beta.beta_thinking_block_param import (
    BetaThinkingBlockParam,
)
from anthropic.types.beta.beta_thinking_delta import BetaThinkingDelta
from anthropic.types.beta.beta_tool_computer_use_20250124_param import (
    BetaToolComputerUse20250124Param,
)
from anthropic.types.beta.beta_tool_param import BetaToolParam
from anthropic.types.beta.beta_tool_result_block_param import (
    BetaToolResultBlockParam,
)
from anthropic.types.beta.beta_tool_union_param import BetaToolUnionParam
from anthropic.types.beta.beta_tool_use_block import BetaToolUseBlock
from anthropic.types.beta.beta_tool_use_block_param import BetaToolUseBlockParam
from anthropic.types.beta.beta_url_image_source_param import (
    BetaURLImageSourceParam,
)
from anthropic.types.beta.beta_usage import BetaUsage
from anthropic.types.model import Model
from pydantic import BaseModel, Field
from pydantic.type_adapter import TypeAdapter

from conatus.actions.json_schema import generate_openai_json_schema
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentReasoningPart,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    IncompleteAssistantAIMessageContentPart,
    IncompleteAssistantAIMessageContentReasoningPart,
    IncompleteAssistantAIMessageContentTextPart,
    IncompleteAssistantAIMessageContentToolCallPart,
    UserAIMessageContentImagePart,
    UserAIMessageContentPart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AssistantAIMessage,
    ConversationAIMessage,
    IncompleteAssistantAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, OutputSchemaType
from conatus.models.inputs_outputs.response import (
    FinishReasons,
    IncompleteAIResponse,
)
from conatus.models.inputs_outputs.tool_calls import (
    ComputerUseAction,
    ComputerUseConfig,
    ComputerUseEnvironment,
    CUCursorPosition,
    CUDrag,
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
from conatus_common._types import ParamType

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (
        TypedDict,  # pyright: ignore[reportUnreachable]
    )

if TYPE_CHECKING:
    from conatus_common.runtime_protocols import RuntimeVariable


class AnthropicKeypress(BaseModel):
    """Anthropic keypress action."""

    action: Literal["key"]
    text: str


class AnthropicKeypressHold(BaseModel):
    """Anthropic keypress hold action."""

    action: Literal["hold_key"]
    duration: float
    text: str


class AnthropicType(BaseModel):
    """Anthropic type action."""

    action: Literal["type"]
    text: str
    coordinate: tuple[int, int] | None = None


class AnthropicCursorPosition(BaseModel):
    """Anthropic cursor position action."""

    action: Literal["cursor_position"]


class AnthropicMouseMove(BaseModel):
    """Anthropic mouse move action."""

    action: Literal["mouse_move"]
    coordinate: tuple[int, int]


class AnthropicLeftMouseDown(BaseModel):
    """Anthropic left mouse down action."""

    action: Literal["left_mouse_down"]
    coordinate: tuple[int, int] | None = None


class AnthropicLeftMouseUp(BaseModel):
    """Anthropic left mouse up action."""

    action: Literal["left_mouse_up"]
    coordinate: tuple[int, int] | None = None


class AnthropicLeftMouseClick(BaseModel):
    """Anthropic left mouse click action."""

    action: Literal["left_click"]
    coordinate: tuple[int, int] | None = None


class AnthropicLeftMouseDrag(BaseModel):
    """Anthropic left mouse drag action."""

    action: Literal["left_click_drag"]
    start_coordinate: tuple[int, int]
    coordinate: tuple[int, int]


class AnthropicRightClick(BaseModel):
    """Anthropic right click action."""

    action: Literal["right_click"]
    coordinate: tuple[int, int] | None = None


class AnthropicMiddleClick(BaseModel):
    """Anthropic middle click action."""

    action: Literal["middle_click"]
    coordinate: tuple[int, int] | None = None


class AnthropicLeftMouseDoubleClick(BaseModel):
    """Anthropic left mouse double click action."""

    action: Literal["double_click"]
    coordinate: tuple[int, int] | None = None


class AnthropicLeftMouseTripleClick(BaseModel):
    """Anthropic left mouse triple click action."""

    action: Literal["triple_click"]
    coordinate: tuple[int, int] | None = None


class AnthropicScroll(BaseModel):
    """Anthropic scroll action."""

    action: Literal["scroll"]
    scroll_amount: int
    scroll_direction: Literal["up", "down", "left", "right"]
    coordinate: tuple[int, int] | None = None


class AnthropicWait(BaseModel):
    """Anthropic wait action."""

    action: Literal["wait"]
    duration: float


class AnthropicScreenshot(BaseModel):
    """Anthropic screenshot action."""

    action: Literal["screenshot"]


AnthropicComputerUseAction = (
    AnthropicKeypress
    | AnthropicKeypressHold
    | AnthropicType
    | AnthropicCursorPosition
    | AnthropicMouseMove
    | AnthropicLeftMouseDown
    | AnthropicLeftMouseUp
    | AnthropicLeftMouseClick
    | AnthropicLeftMouseDrag
    | AnthropicRightClick
    | AnthropicMiddleClick
    | AnthropicLeftMouseDoubleClick
    | AnthropicLeftMouseTripleClick
    | AnthropicScroll
    | AnthropicWait
    | AnthropicScreenshot
)


class AnthropicComputerUse(BaseModel):
    """The computer use config for Anthropic."""

    id: str
    input: AnthropicComputerUseAction = Field(discriminator="action")
    name: str
    type: Literal["tool_use"]


class AnthropicConverters:
    """Conversion functions for Anthropic."""

    # Little hack for type hinting
    class CUActionKwargs(TypedDict):
        """The kwargs for the computer use action."""

        environment_variable: "RuntimeVariable"
        environment: ComputerUseEnvironment
        call_id: str

    @staticmethod
    def anthropic_computer_use_block_to_tool_call(  # noqa: C901, PLR0911, PLR0912
        block: BetaToolUseBlock,
        cu_config: ComputerUseConfig,
    ) -> ComputerUseAction:
        """Convert an Anthropic computer use block to a tool call.

        Args:
            block: The Anthropic computer use block to convert.
            cu_config: The computer use config to use.

        Returns:
            The tool call.
        """
        tool_call = AnthropicComputerUse(**block.to_dict())  # type: ignore[arg-type]  # pyright: ignore[reportArgumentType]
        kwargs: AnthropicConverters.CUActionKwargs = {
            "environment_variable": cu_config["environment_variable"],
            "environment": cu_config["environment"],
            "call_id": block.id,
        }
        match tool_call.input:
            case AnthropicKeypress():
                return CUKeypress(
                    keys=tool_call.input.text.split("+"), **kwargs
                )
            case AnthropicKeypressHold():
                return CUKeypressHold(
                    keys=tool_call.input.text.split("+"),
                    duration=tool_call.input.duration,
                    **kwargs,
                )
            case AnthropicType():
                return CUType(text=tool_call.input.text, **kwargs)
            case AnthropicCursorPosition():
                return CUCursorPosition(**kwargs)
            case AnthropicMouseMove():
                return CUMove(xy=tool_call.input.coordinate, **kwargs)
            case AnthropicLeftMouseDown():
                return CULeftMouseDown(xy=tool_call.input.coordinate, **kwargs)
            case AnthropicLeftMouseUp():
                return CULeftMouseUp(xy=tool_call.input.coordinate, **kwargs)
            case AnthropicLeftMouseClick():
                return CULeftMouseClick(xy=tool_call.input.coordinate, **kwargs)
            case AnthropicLeftMouseDrag():
                return CUDrag(
                    xy=[
                        tool_call.input.start_coordinate,
                        tool_call.input.coordinate,
                    ],
                    **kwargs,
                )
            case AnthropicLeftMouseDoubleClick():
                return CULeftMouseDoubleClick(
                    xy=tool_call.input.coordinate, **kwargs
                )
            case AnthropicLeftMouseTripleClick():
                return CULeftMouseTripleClick(
                    xy=tool_call.input.coordinate, **kwargs
                )
            case AnthropicRightClick():
                return CURightClick(xy=tool_call.input.coordinate, **kwargs)
            case AnthropicMiddleClick():
                return CUMiddleClick(xy=tool_call.input.coordinate, **kwargs)
            case AnthropicScroll():
                return CUScroll(
                    start_xy=tool_call.input.coordinate,
                    direction=tool_call.input.scroll_direction,
                    magnitude=tool_call.input.scroll_amount,
                    **kwargs,
                )
            case AnthropicWait():
                return CUWait(duration=tool_call.input.duration, **kwargs)
            case AnthropicScreenshot():  # pragma: no branch
                return CUScreenshot(**kwargs)

    @staticmethod
    def anthropic_block_to_assistant_msg_parts(
        block: BetaContentBlock,
        cu_config: ComputerUseConfig | None = None,
        *,
        model: Model | None = None,
        index: int | None = None,
    ) -> list[
        IncompleteAssistantAIMessageContentPart
        | AssistantAIMessageContentToolCallPart
    ]:
        """Convert an Anthropic block to an assistant message part.

        Args:
            block: The Anthropic block to convert.
            cu_config: The computer use config to use.
            model: The model that produced the block.
            index: The index of the block.

        Returns:
            The assistant message part.
        """
        self_: type[AnthropicConverters] = AnthropicConverters
        match block:
            case BetaTextBlock():
                return [
                    IncompleteAssistantAIMessageContentTextPart(
                        text=block.text,
                    )
                ]
            case BetaThinkingBlock():
                return [
                    IncompleteAssistantAIMessageContentReasoningPart(
                        reasoning=block.thinking,
                        uid=block.signature,
                        model_name=model,
                        index=index,
                    )
                ]
            case BetaRedactedThinkingBlock():
                return [
                    IncompleteAssistantAIMessageContentReasoningPart(
                        reasoning=block.data,
                        is_redacted=True,
                        model_name=model,
                        index=index,
                    )
                ]
            case BetaToolUseBlock():
                if cu_config is None or block.name != "computer":
                    if str(block.input) == "{}":
                        block_input = ""
                    else:
                        block_input = str(block.input)
                    return [
                        IncompleteAssistantAIMessageContentToolCallPart(
                            tool_call=IncompleteAIToolCall(
                                call_id=block.id,
                                name=block.name,
                                returned_arguments=block_input,
                                could_be_structured_output=True,
                                index=index,
                            ),
                            uid=block.id,
                        )
                    ]
                return [
                    AssistantAIMessageContentToolCallPart(
                        tool_call=self_.anthropic_computer_use_block_to_tool_call(
                            block, cu_config
                        ),
                        uid=block.id,
                    )
                ]
            case _:  # pragma: no branch
                msg = "Server-side search is not supported in Conatus."
                raise NotImplementedError(msg)

    @staticmethod
    def anthropic_delta_to_assistant_msg_parts(
        delta: BetaRawContentBlockDelta,
        index: int,
        model_name: Model | None = None,
    ) -> IncompleteAssistantAIMessageContentPart | None:
        """Convert an Anthropic delta to an assistant message part.

        Args:
            delta: The Anthropic delta to convert.
            model_name: The name of the model that produced the delta.
            index: The index of the delta.

        Returns:
            The assistant message part.
        """
        match delta:
            case BetaTextDelta():
                return IncompleteAssistantAIMessageContentTextPart(
                    text=delta.text,
                )
            case BetaInputJSONDelta():
                return IncompleteAssistantAIMessageContentToolCallPart(
                    tool_call=IncompleteAIToolCall(
                        call_id=None,
                        name=None,
                        returned_arguments=delta.partial_json,
                        index=index,
                        could_be_structured_output=True,
                    ),
                    uid=None,
                )
            case BetaCitationsDelta():
                return None
            case BetaThinkingDelta():
                return IncompleteAssistantAIMessageContentReasoningPart(
                    reasoning=delta.thinking,
                    uid=None,
                    model_name=model_name,
                    index=index,
                )
            case BetaSignatureDelta():  # pragma: no branch
                return IncompleteAssistantAIMessageContentReasoningPart(
                    reasoning=None,
                    uid=delta.signature,
                    model_name=model_name,
                    index=index,
                )

    @staticmethod
    def anthropic_message_to_ai_message(
        message: BetaMessage,
        cu_config: ComputerUseConfig | None = None,
    ) -> IncompleteAssistantAIMessage:
        """Convert an Anthropic message to an AI message.

        Args:
            message: The Anthropic message to convert.
            cu_config: The computer use config to use.

        Returns:
            The AI message.
        """
        self_ = AnthropicConverters
        all_content_parts: list[
            IncompleteAssistantAIMessageContentPart
            | AssistantAIMessageContentToolCallPart
        ] = []
        for content_part in message.content:
            all_content_parts.extend(
                self_.anthropic_block_to_assistant_msg_parts(
                    block=content_part,
                    cu_config=cu_config,
                    model=message.model,
                )
            )
        return IncompleteAssistantAIMessage(content=all_content_parts)

    @staticmethod
    def anthropic_response_to_ai_response(
        response: BetaMessage,
        prompt: AIPrompt[OutputSchemaType],
    ) -> IncompleteAIResponse[OutputSchemaType]:
        """Convert an Anthropic response to an AI response.

        Args:
            response: The Anthropic response to convert.
            prompt: The prompt that was used to generate the response.

        Returns:
            The AI response.
        """
        message_received = AnthropicConverters.anthropic_message_to_ai_message(
            response,
            prompt.computer_use_config,
        )
        return IncompleteAIResponse(
            prompt=prompt,
            message_received=message_received,
            finish_reason=AnthropicConverters.anthropic_stop_reason_to_finish_reason(
                response.stop_reason,
            ),
            usage=AnthropicConverters.anthropic_usage_to_completion_usage(
                response.usage,
                model_name=response.model,
            ),
            uid=response.id,
        )

    @staticmethod
    def anthropic_stop_reason_to_finish_reason(  # noqa: PLR0911
        stop_reason: Literal[
            "end_turn",
            "max_tokens",
            "stop_sequence",
            "tool_use",
            "pause_turn",
            "refusal",
        ]
        | None,
    ) -> FinishReasons | None:
        """Convert an Anthropic stop reason to a finish reason.

        Args:
            stop_reason: The Anthropic stop reason to convert.

        Returns:
            The finish reason.
        """
        match stop_reason:
            case "end_turn":
                return "stop"
            case "max_tokens":
                return "length"
            case "stop_sequence":
                return "stop"
            case "tool_use":
                return "tool_calls"
            case "pause_turn":
                return "timeout"
            case "refusal":
                return "content_filter"
            case None:  # pragma: no cover
                return None

    @staticmethod
    def anthropic_usage_to_completion_usage(
        usage: BetaUsage,
        model_name: Model | None = None,
    ) -> CompletionUsage:
        """Convert an Anthropic usage to a completion usage.

        Args:
            usage: The Anthropic usage to convert.
            model_name: The name of the model that produced the usage.

        Returns:
            The completion usage.
        """
        return CompletionUsage(
            model_name=model_name,
            prompt_tokens=usage.input_tokens,
            completion_tokens=usage.output_tokens,
            total_tokens=usage.input_tokens + usage.output_tokens,
            cached_used_tokens=usage.cache_read_input_tokens,
            cached_created_tokens=usage.cache_creation_input_tokens,
            usage_was_never_given=False,
        )

    @staticmethod
    def ai_prompt_to_anthropic_messages(
        messages: Iterable[ConversationAIMessage],
    ) -> list[BetaMessageParam]:
        """Convert an AI prompt to a list of Anthropic messages.

        Args:
            messages: The messages to convert.

        Returns:
            The list of Anthropic messages.
        """
        return [
            AnthropicConverters.ai_message_to_anthropic_message(message)
            for message in messages
        ]

    @staticmethod
    def ai_message_to_anthropic_message(
        message: ConversationAIMessage,
    ) -> BetaMessageParam:
        """Convert an AI message to an Anthropic message.

        Args:
            message: The AI message to convert.

        Returns:
            The list of Anthropic messages.
        """
        self_ = AnthropicConverters
        match message:
            case UserAIMessage():
                return self_.user_ai_message_to_anthropic_message(message)
            case AssistantAIMessage():
                return self_.assistant_ai_message_to_anthropic_message(message)
            case ToolResponseAIMessage():  # pragma: no branch
                return BetaMessageParam(
                    content=[
                        self_.tool_response_ai_message_to_anthropic_message(
                            message
                        )
                    ],
                    role="user",
                )

    @staticmethod
    def user_ai_message_to_anthropic_message(
        message: UserAIMessage,
    ) -> BetaMessageParam:
        """Convert a user AI message to an Anthropic message.

        Args:
            message: The user AI message to convert.

        Returns:
            The Anthropic message.
        """
        self_ = AnthropicConverters
        return BetaMessageParam(
            content=message.content
            if isinstance(message.content, str)
            else self_.user_ai_msg_content_parts_to_anthropic_content_parts(
                list(message.content)
            ),
            role="user",
        )

    @staticmethod
    def user_ai_msg_content_parts_to_anthropic_content_parts(
        content_parts: list[UserAIMessageContentPart],
    ) -> list[BetaTextBlockParam | BetaImageBlockParam]:
        """Convert to Anthropic content parts.

        Args:
            content_parts: The list of user AI message content parts to convert.

        Returns:
            The list of Anthropic content parts.
        """
        new_content_parts: list[BetaTextBlockParam | BetaImageBlockParam] = []
        for content_part in content_parts:
            match content_part:
                case UserAIMessageContentTextPart():
                    new_content_parts.append(
                        BetaTextBlockParam(
                            text=content_part.text,
                            type="text",
                        )
                    )
                case UserAIMessageContentImagePart():  # pragma: no branch
                    if content_part.is_base64:
                        new_content_parts.append(
                            BetaImageBlockParam(
                                source=BetaBase64ImageSourceParam(
                                    data=content_part.image_data,
                                    media_type="image/jpeg",
                                    type="base64",
                                ),
                                type="image",
                            )
                        )
                    else:
                        new_content_parts.append(
                            BetaImageBlockParam(
                                source=BetaURLImageSourceParam(
                                    url=content_part.image_data,
                                    type="url",
                                ),
                                type="image",
                            )
                        )
        return new_content_parts

    @staticmethod
    def assistant_ai_message_to_anthropic_message(
        message: AssistantAIMessage,
    ) -> BetaMessageParam:
        """Convert an assistant AI message to an Anthropic message.

        Args:
            message: The assistant AI message to convert.

        Returns:
            The Anthropic message.
        """
        new_content_parts: list[
            BetaTextBlockParam
            | BetaToolUseBlockParam
            | BetaThinkingBlockParam
            | BetaRedactedThinkingBlockParam
        ] = []
        for content_part in message.content:
            match content_part:
                case AssistantAIMessageContentTextPart():
                    new_content_parts.append(
                        BetaTextBlockParam(text=content_part.text, type="text")
                    )
                case AssistantAIMessageContentToolCallPart():
                    new_content_parts.append(
                        BetaToolUseBlockParam(
                            id=content_part.tool_call.call_id or "",
                            name=content_part.tool_call.name,
                            input=content_part.tool_call.arguments_as_dict,
                            type="tool_use",
                        )
                    )
                case AssistantAIMessageContentRefusalPart():
                    new_content_parts.append(
                        BetaTextBlockParam(
                            text=content_part.refusal,
                            type="text",
                        )
                    )
                case AssistantAIMessageContentReasoningPart():  # pragma: no branch # noqa: E501
                    if content_part.is_redacted:
                        new_content_parts.append(
                            BetaRedactedThinkingBlockParam(
                                data=content_part.reasoning,
                                type="redacted_thinking",
                            )
                        )
                    else:
                        new_content_parts.append(
                            BetaThinkingBlockParam(
                                thinking=content_part.reasoning,
                                type="thinking",
                                signature=content_part.uid or "",
                            )
                        )
        return BetaMessageParam(content=new_content_parts, role="assistant")

    @staticmethod
    def tool_response_ai_message_to_anthropic_message(
        message: ToolResponseAIMessage,
    ) -> BetaToolResultBlockParam:
        """Convert a tool response AI message to an Anthropic message.

        Args:
            message: The tool response AI message to convert.

        Returns:
            The Anthropic message.
        """
        if not message.for_computer_use:
            return BetaToolResultBlockParam(
                tool_use_id=message.tool_call_id or "",
                content=message.content_as_string,
                type="tool_result",
                is_error=not message.success,
            )
        return BetaToolResultBlockParam(
            tool_use_id=message.tool_call_id or "",
            content=[
                BetaImageBlockParam(
                    source=BetaBase64ImageSourceParam(
                        data=str(
                            message.content.get("computer_use_output", "")
                        ),
                        media_type="image/jpeg",
                        type="base64",
                    ),
                    type="image",
                )
            ],
            type="tool_result",
            is_error=not message.success,
        )

    @staticmethod
    def ai_prompt_tools_to_anthropic_tools(
        prompt: AIPrompt,
    ) -> list[BetaToolUnionParam]:
        """Convert an AI prompt to a list of Anthropic tools.

        Args:
            prompt: The AI prompt to convert.

        Returns:
            The list of Anthropic tools.
        """
        if prompt.tools is None:
            return []
        function_tools: list[BetaToolUnionParam] = []
        for tool in prompt.tools:
            function_definition = generate_openai_json_schema(
                json_schema_pydantic_model=tool.json_schema_pydantic_model,
                strict_mode=True,
            )
            function_tools.append(
                BetaToolParam(
                    name=function_definition["name"],
                    description=function_definition["description"],
                    input_schema=function_definition["parameters"],
                )
            )
        computer_use_config = prompt.computer_use_config
        if computer_use_config is not None:
            function_tools.append(
                BetaToolComputerUse20250124Param(
                    name="computer",
                    display_height_px=computer_use_config["display_height"],
                    display_width_px=computer_use_config["display_width"],
                    type="computer_20250124",
                )
            )
        return function_tools

    @staticmethod
    def anthropic_chunk_to_incomplete_ai_response(
        chunk: BetaRawMessageStreamEvent,
        prompt: AIPrompt[OutputSchemaType],
        model_name: Model,
    ) -> IncompleteAIResponse[OutputSchemaType] | None:
        """Convert an Anthropic chunk to an incomplete AI response.

        Args:
            chunk: The Anthropic chunk to convert.
            prompt: The prompt that was used to generate the response.
            model_name: The name of the model that produced the chunk.

        Returns:
            The incomplete AI response.
        """
        self_ = AnthropicConverters
        content_parts: list[
            IncompleteAssistantAIMessageContentPart
            | AssistantAIMessageContentToolCallPart
        ] = []
        finish_reason: FinishReasons | None = None
        usage: CompletionUsage | None = None
        match chunk:
            case BetaRawMessageStartEvent():
                return self_.anthropic_response_to_ai_response(
                    chunk.message, prompt
                )
            case BetaRawMessageDeltaEvent():
                usage = CompletionUsage(
                    completion_tokens=chunk.usage.output_tokens,
                    usage_was_never_given=False,
                )
                finish_reason = self_.anthropic_stop_reason_to_finish_reason(
                    chunk.delta.stop_reason
                )
            case BetaRawMessageStopEvent():
                return None
            case BetaRawContentBlockStartEvent():
                content_parts.extend(
                    self_.anthropic_block_to_assistant_msg_parts(
                        block=chunk.content_block,
                        cu_config=prompt.computer_use_config,
                        model=model_name,
                        index=chunk.index,
                    )
                )
            case BetaRawContentBlockDeltaEvent():
                content_part = self_.anthropic_delta_to_assistant_msg_parts(
                    chunk.delta,
                    chunk.index,
                    model_name,
                )
                if content_part is not None:
                    content_parts.append(content_part)
            case BetaRawContentBlockStopEvent():  # pragma: no branch
                return None

        return IncompleteAIResponse(
            prompt=prompt,
            message_received=IncompleteAssistantAIMessage(
                content=content_parts,
            ),
            finish_reason=finish_reason,
            usage=usage,
        )

    @staticmethod
    def convert_output_schema_to_anthropic_tool(
        output_schema: TypeAdapter[ParamType] | None,
        *,
        strict_mode: bool = True,
    ) -> tuple[BetaToolParam, bool] | tuple[None, Literal[False]]:
        """Convert an output schema to an Anthropic output schema.

        Args:
            output_schema: The output schema to convert.
            strict_mode: Whether to use strict mode.

        Returns:
            If the output schema is not provided, returns None and False.
                Otherwise, returns the Anthropic output schema and a boolean
                indicating whether the schema has been converted from a
                non-object type to an item object.
        """
        if output_schema is None:
            return None, False
        definition, conversion_was_necessary = generate_openai_json_schema(
            json_schema_pydantic_model=output_schema,
            strict_mode=strict_mode,
            convert_non_objects_to_objects=True,
        )
        return BetaToolParam(
            name=definition["name"],
            description=definition["description"],
            input_schema=definition["parameters"],
        ), conversion_was_necessary
