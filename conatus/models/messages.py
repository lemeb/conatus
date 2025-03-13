"""Common interface for AI messages."""
# pyright: reportImportCycles=false
# ruff: noqa: DOC201

from __future__ import annotations

import json
import sys
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from typing import (
    TYPE_CHECKING,
    Literal,
    cast,
    overload,
)

from conatus.models.prices import prices_dict
from conatus.utils.common_processing import extract_code_blocks

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence

    from pydantic._internal._model_construction import ModelMetaclass

    from conatus._types import ParamType
    from conatus.actions.action import Action
    from conatus.utils.common_types import JSONType


@dataclass
class DeveloperAIMessage:
    """Developer message.

    We make the distinction between developer messages and system messages
    because different AI providers have different terminologies.

    See [`SystemAIMessage`][conatus.models.messages.SystemAIMessage] for its
    counterpart.
    """

    content: str
    """The content of the developer message."""

    role: Literal["developer"] = "developer"
    """The role of the developer message. Always `"developer"`."""

    def to_markdown(self) -> str:
        """Get the text of the developer message."""
        return f"## Developer message\n\n{self.content}"

    @property
    def all_text(self) -> str:
        """Get the text of the developer message."""
        return self.content


@dataclass
class SystemAIMessage:
    """System message.

    We make the distinction between developer messages and system messages
    because different AI providers have different terminologies.

    See [`DeveloperAIMessage`][conatus.models.messages.DeveloperAIMessage] for
    its counterpart.
    """

    content: str
    """The content of the system message."""

    role: Literal["system"] = "system"
    """The role of the system message. Always `"system"`."""

    def to_markdown(self) -> str:
        """Get the text of the system message."""
        return f"## System message\n\n{self.content}"

    @property
    def all_text(self) -> str:
        """Get the text of the system message."""
        return self.content


@dataclass
class UserAIMessageContentTextPart:
    """The content part of a user message that contains text."""

    text: str
    """The text of the user message content part."""

    type: Literal["text"] = "text"
    """The type of the user message content part. Always `"text"`."""

    def to_markdown(self) -> str:
        """Get the text of the user message content part."""
        return f"### User message content part\n\n{self.text}"

    @property
    def all_text(self) -> str:
        """Get the text of the user message content part."""
        return self.text


@dataclass
class UserAIMessageContentImagePart:
    """The content part of a user message that contains an image."""

    image_data: str
    """The URL of the image or the base64 encoded image data."""

    is_base64: bool
    """Whether the image is base64 encoded.

    If `True`, the `image_data` field is the base64 encoded image data.
    If `False`, the `image_data` field is the URL of the image.

    Note that URL retrieval is only supported by OpenAI.
    """

    detail: Literal["auto", "low", "high"] | None = "auto"
    """The detail level of the image.

    Only supported by OpenAI.

    Learn more in the
    [OpenAI Vision guide](https://platform.openai.com/docs/guides/vision#low-or-high-fidelity-image-understanding).
    """

    type: Literal["image"] = "image"
    """The type of the user message content part. Always `"image"`."""

    def to_markdown(self) -> str:
        """Get the text of the user message content part."""
        return (
            "### User message image content part\n\n"
            "This image is encoded in base64 or is a URL.\n"
            f"{self.image_data}"
        )

    @property
    def all_text(self) -> str:
        """Get the text of the user message content part."""
        return self.image_data


UserAIMessageContentPart = (
    UserAIMessageContentTextPart | UserAIMessageContentImagePart
)
"""The content part of a user message.

AI APIs allow a message to consist of multiple parts, such as text and images.
"""


@dataclass
class UserAIMessage:
    """User message."""

    content: str | Iterable[UserAIMessageContentPart]
    """The content of the user message."""

    role: Literal["user"] = "user"
    """The role of the user message. Always `"user"`."""

    @property
    def all_text(self) -> str:
        """Get the text of the user message."""
        if isinstance(self.content, str):
            return self.content
        return "\n".join(part.all_text for part in self.content)

    def to_markdown(self) -> str:
        """Get the text of the user message."""
        return "## User message\n\n" + (
            f"{'\n\n'.join(part.to_markdown() for part in self.content)}"
            if not isinstance(self.content, str)
            else self.content
        )


def _merge_str_none_args(
    left: str | None,
    right: str | None,
    *,
    concatenate_if_equal: bool = True,
) -> str | None:
    """Merge two string or None arguments.

    Args:
        left: The left string or None.
        right: The right string or None.
        concatenate_if_equal: Whether to concatenate the strings if they are
            equal.

    Returns:
        The merged string or None.
    """
    if left is None and right is None:
        return None
    if left is None:
        return right
    if right is None:
        return left
    if not concatenate_if_equal and left == right:
        return left
    return f"{left}{right}"


class Addable(ABC):
    """Addable class."""

    @abstractmethod
    def __add__(self, other: Self | None) -> Self:
        """Add an incomplete tool call to an incomplete tool call.

        Args:
            other: The other incomplete tool call.

        Returns:
            The sum of the two incomplete tool calls.
        """

    def __radd__(self, other: Self | None) -> Self:
        """Add an incomplete tool call to an incomplete tool call.

        Args:
            other: The other incomplete tool call.

        Returns:
            The sum of the two incomplete tool calls.
        """
        return self.__add__(other)


@dataclass
class AssistantAIMessageContentTextPart:
    """The content part of an assistant message that contains text."""

    text: str
    """The text of the assistant message content part."""

    uid: str | None = None
    """The ID of the assistant message content part.

    This should be given by the AI provider.
    """

    type: Literal["text"] = "text"
    """The type of the assistant message content part. Always `"text"`."""

    def to_markdown(self) -> str:
        """Get the text of the assistant message content part."""
        return f"### Text\n\n{self.text}"

    @property
    def all_text(self) -> str:
        """Get the text of the assistant message content part."""
        return self.text


@dataclass
class IncompleteAssistantAIMessageContentTextPart(Addable):
    """The content part of an assistant message that contains text."""

    text: str | None = None
    """The text of the assistant message content part."""

    uid: str | None = None
    """The ID of the assistant message content part.

    This should be given by the AI provider.
    """

    type: Literal["text"] = "text"
    """The type of the assistant message content part. Always `"text"`."""

    @override
    def __add__(self, other: Self | None) -> Self:
        if other is None:
            return self
        return type(self)(
            text=_merge_str_none_args(
                left=self.text,
                right=other.text,
                concatenate_if_equal=True,
            ),
            uid=_merge_str_none_args(
                left=self.uid,
                right=other.uid,
                concatenate_if_equal=False,
            ),
        )

    def complete(self) -> AssistantAIMessageContentTextPart:
        """Convert an incomplete text part to a complete text part.

        Returns:
            The complete text part.
        """
        return AssistantAIMessageContentTextPart(
            text=self.text or "",
            uid=self.uid,
        )


@dataclass
class AIToolCall:
    """Tool call by the AI.

    This is contained in the [`AssistantAIMessage`
    ][conatus.models.messages.AssistantAIMessage].

    This is the tool call data returned by the AI provider. What's raw about it
    is the `arguments` field, which is a stringified JSON.

    We also provide properties to convert the `returned_arguments` field to a
    dictionary or a stringified JSON.
    """

    call_id: str
    """The ID of the tool call, as given by the AI provider.

    This is the ID of the tool call as given by the AI provider. Some providers
    require that tool responses reference the ID of the tool call.
    """

    name: str
    """The name of the tool called."""

    returned_arguments: dict[str, ParamType] | str
    """The arguments of the tool call, as returned by the AI.

    We do not apply any pre-processing to the arguments, so they can be either
    a dictionary or a stringified JSON.

    The [`arguments_as_dict`
    ][conatus.models.messages.AIToolCall.arguments_as_dict] property converts
    the stringified JSON to a dictionary if necessary.

    The [`arguments_as_str`
    ][conatus.models.messages.AIToolCall.arguments_as_str] property returns the
    stringified JSON.
    """

    type: Literal["function"] = "function"
    """The type of the tool call. Always `"function"`."""

    requires_local_execution: bool = True
    """Whether the tool call requires local execution.

    If `False`, the tool calls is meant to be executed on the server side.
    """

    @property
    def arguments_as_dict(
        self,
    ) -> dict[str, ParamType]:
        """The arguments of the tool call as a dictionary.

        Returns:
            The arguments of the tool call as a dictionary.

        Raises:
            TypeError: If the returned arguments are not a dictionary.
        """
        if isinstance(self.returned_arguments, str):
            processed = json.loads(  # pyright: ignore[reportAny]
                self.returned_arguments
            )
            if not isinstance(processed, dict):
                msg = (
                    "The returned arguments are not a dictionary. "
                    "This is likely a bug in the AI provider."
                )
                raise TypeError(msg)
            return cast("dict[str, ParamType]", processed)
        return self.returned_arguments

    @property
    def arguments_as_str(self) -> str:
        """The arguments of the tool call as a string.

        Converts the dictionary to a stringified JSON if necessary.

        Returns:
            The arguments of the tool call as a string.
        """
        if isinstance(self.returned_arguments, dict):
            return json.dumps(self.returned_arguments)
        return self.returned_arguments


@dataclass
class IncompleteAIToolCall(Addable):
    """Incomplete tool call."""

    call_id: str | None = None
    """The ID of the tool call.

    This is the ID of the tool call as given by the AI provider. Some providers
    require that tool responses reference the ID of the tool call.
    """

    name: str | None = None
    """The name of the tool call."""

    returned_arguments: str | None = None
    """The arguments of the tool call, as returned by the AI."""

    type: Literal["function"] = "function"
    """The type of the tool call. Always `"function"`."""

    index: int | str | None = None
    """The index of the tool call.

    We assume that in the case of additions, the index is the same between
    `self` and `other`. It's the responsibility of the caller to ensure that
    this is the case.
    """

    requires_local_execution: bool = True
    """Whether the tool call requires local execution.

    If `False`, the tool calls is meant to be executed on the server side.
    """

    @override
    def __add__(self, other: Self | None) -> Self:
        if other is None:
            return self
        return type(self)(
            index=self.index,
            call_id=_merge_str_none_args(
                left=self.call_id,
                right=other.call_id,
                concatenate_if_equal=False,
            ),
            name=_merge_str_none_args(
                left=self.name,
                right=other.name,
                concatenate_if_equal=True,
            ),
            returned_arguments=_merge_str_none_args(
                left=self.returned_arguments,
                right=other.returned_arguments,
                concatenate_if_equal=True,
            ),
        )

    def complete(self) -> AIToolCall:
        """Create an AIToolCall from an incomplete tool call.

        Returns:
            The complete tool call.
        """
        return AIToolCall(
            call_id=self.call_id or "",
            name=self.name or "",
            returned_arguments=self.returned_arguments or "",
            type=self.type,
        )


@dataclass
class CUAction:
    """A computer use action."""

    @property
    def arguments_as_str(self) -> str:
        """The arguments of the action as a string."""
        return str(asdict(self))

    @property
    def arguments_as_dict(self) -> dict[str, JSONType]:
        """The arguments of the action as a dictionary."""
        return asdict(self)

    @property
    def name(self) -> str:
        """The name of the action."""
        return "computer_use"

    @property
    def requires_local_execution(self) -> bool:
        """Whether the action requires local execution."""
        requires_local_execution = getattr(
            self, "_requires_local_execution", None
        )
        if requires_local_execution is None:
            self.requires_local_execution = True
        return self._requires_local_execution

    @requires_local_execution.setter
    def requires_local_execution(self, value: bool) -> None:
        """Set whether the action requires local execution."""
        self._requires_local_execution: bool = value  # pyright: ignore[reportUninitializedInstanceVariable]

    @property
    def call_id(self) -> str:
        """The call ID of the action."""
        call_id = getattr(self, "_call_id", None)
        if call_id is None:
            self._call_id: str = ""  # pyright: ignore[reportUninitializedInstanceVariable]
        return self._call_id

    @call_id.setter
    def call_id(self, value: str) -> None:
        """Set the call ID of the action."""
        self._call_id = value

    @property
    def returned_arguments(self) -> str | None:
        """The returned arguments of the action."""
        return self.arguments_as_str


@dataclass
class CULeftMouseDown(CUAction):
    """A left mouse down action."""

    xy: tuple[int, int] | None = None
    """The coordinates of the mouse down."""

    type: Literal["left_mouse_down"] = "left_mouse_down"
    """The type of the action. Always `"left_mouse_down"`."""


@dataclass
class CULeftMouseUp(CUAction):
    """A left mouse up action."""

    xy: tuple[int, int] | None = None
    """The coordinates of the mouse up."""

    type: Literal["left_mouse_up"] = "left_mouse_up"
    """The type of the action. Always `"left_mouse_up"`."""


@dataclass
class CULeftMouseClick(CUAction):
    """A left mouse click action."""

    xy: tuple[int, int] | None = None
    """The coordinates of the mouse click."""

    type: Literal["left_mouse_click"] = "left_mouse_click"
    """The type of the action. Always `"left_mouse_click"`."""


@dataclass
class CULeftMouseDoubleClick(CUAction):
    """A left mouse double click action."""

    xy: tuple[int, int] | None = None
    """The coordinates of the mouse double click."""

    type: Literal["left_mouse_double_click"] = "left_mouse_double_click"
    """The type of the action. Always `"left_mouse_double_click"`."""


@dataclass
class CULeftMouseTripleClick(CUAction):
    """A left mouse triple click action."""

    xy: tuple[int, int] | None = None
    """The coordinates of the mouse triple click."""

    type: Literal["left_mouse_triple_click"] = "left_mouse_triple_click"
    """The type of the action. Always `"left_mouse_triple_click"`."""


@dataclass
class CUMiddleClick(CUAction):
    """A middle click action."""

    xy: tuple[int, int] | None = None
    """The coordinates of the middle click."""

    type: Literal["middle_click"] = "middle_click"
    """The type of the action. Always `"middle_click"`."""


@dataclass
class CURightClick(CUAction):
    """A right click action."""

    xy: tuple[int, int] | None = None
    """The coordinates of the right click."""

    type: Literal["right_click"] = "right_click"
    """The type of the action. Always `"right_click"`."""


@dataclass
class CUBackClick(CUAction):
    """A back click action."""

    xy: tuple[int, int] | None = None
    """The coordinates of the back click."""

    type: Literal["back_click"] = "back_click"
    """The type of the action. Always `"back_click"`."""


@dataclass
class CUForwardClick(CUAction):
    """A forward click action."""

    xy: tuple[int, int] | None = None
    """The coordinates of the forward click."""

    type: Literal["forward_click"] = "forward_click"
    """The type of the action. Always `"forward_click"`."""


@dataclass
class CUDrag(CUAction):
    """A drag action."""

    xy: list[tuple[int, int]]
    """The coordinates of the drag."""

    type: Literal["drag"] = "drag"
    """The type of the action. Always `"drag"`."""


@dataclass
class CUKeypress(CUAction):
    """A keypress action."""

    keys: list[str]
    """The keys to press."""

    type: Literal["keypress"] = "keypress"
    """The type of the action. Always `"keypress"`."""


@dataclass
class CUKeypressHold(CUAction):
    """A keypress hold action."""

    keys: list[str]
    """The keys to press."""

    duration: int
    """The duration of the keypress hold."""

    type: Literal["keypress_hold"] = "keypress_hold"
    """The type of the action. Always `"keypress_hold"`."""


@dataclass
class CUMove(CUAction):
    """A mouse move action."""

    xy: tuple[int, int]
    """The coordinates of the mouse move target."""

    type: Literal["move"] = "move"
    """The type of the action. Always `"move"`."""


@dataclass
class CUScreenshot(CUAction):
    """A screenshot action."""

    type: Literal["screenshot"] = "screenshot"
    """The type of the action. Always `"screenshot"`."""


@dataclass
class CUScroll(CUAction):
    """A scroll action."""

    start_xy: tuple[int, int] | None = None
    """The coordinates of the scroll start."""

    distance_xy: tuple[int, int] | None = None
    """The distance to scroll."""

    magnitude: int | None = None
    """The magnitude of the scroll."""

    direction: Literal["up", "down", "left", "right"] | None = None
    """The direction of the scroll."""

    type: Literal["scroll"] = "scroll"
    """The type of the action. Always `"scroll"`."""


@dataclass
class CUType(CUAction):
    """A type action."""

    text: str
    """The text to type."""

    type: Literal["type"] = "type"
    """The type of the action. Always `"type"`."""


@dataclass
class CUWait(CUAction):
    """A wait action."""

    duration: float | None = None
    """The duration of the wait."""

    type: Literal["wait"] = "wait"
    """The type of the action. Always `"wait"`."""


ComputerUseAction = (
    CULeftMouseDown
    | CULeftMouseUp
    | CULeftMouseClick
    | CULeftMouseDoubleClick
    | CULeftMouseTripleClick
    | CUMiddleClick
    | CURightClick
    | CUBackClick
    | CUForwardClick
    | CUDrag
    | CUKeypress
    | CUKeypressHold
    | CUMove
    | CUScreenshot
    | CUScroll
    | CUType
    | CUWait
)


@dataclass
class AssistantAIMessageContentToolCallPart:
    """The content part of an assistant message that contains a tool call."""

    tool_call: AIToolCall | ComputerUseAction
    """The tool call of the assistant message content part."""

    uid: str | None = None
    """The ID of the assistant message content part.

    This should be given by the AI provider.
    """

    type: Literal["tool_call"] = "tool_call"
    """The type of the assistant message content part. Always `"tool_call"`."""

    def to_markdown(self) -> str:
        """Get the text of the tool call."""
        if isinstance(self.tool_call, AIToolCall):
            requires_local_execution = self.tool_call.requires_local_execution
            name = self.tool_call.name
            arguments_as_str = self.tool_call.arguments_as_str
        else:
            requires_local_execution = True
            name = '"computer_use"'
            arguments_as_str = str(asdict(self.tool_call))

        return (
            "### Tool call"
            + (
                " (executed server-side)"
                if not requires_local_execution
                else ""
            )
            + "\n\n"
            + f"Name: {name}\n"
            + f"Arguments: {arguments_as_str}"
        )

    @property
    def all_text(self) -> None:
        """Get the text of the tool call."""
        return None

    def complete(self) -> AssistantAIMessageContentToolCallPart:
        """Convert an incomplete tool call to a complete tool call.

        In our case, we don't need to do anything.

        Returns:
            The complete tool call.
        """
        return self


@dataclass
class IncompleteAssistantAIMessageContentToolCallPart(Addable):
    """The content part of an assistant message that contains a tool call."""

    tool_call: IncompleteAIToolCall
    """The tool call of the assistant message content part."""

    uid: str | None = None
    """The ID of the assistant message content part.

    This should be given by the AI provider.
    """

    type: Literal["tool_call"] = "tool_call"
    """The type of the assistant message content part. Always `"tool_call"`."""

    @override
    def __add__(self, other: Self | None) -> Self:
        if other is None:
            return self
        return type(self)(
            tool_call=self.tool_call + other.tool_call,
            uid=_merge_str_none_args(
                left=self.uid,
                right=other.uid,
                concatenate_if_equal=False,
            ),
        )

    def complete(self) -> AssistantAIMessageContentToolCallPart:
        """Convert an incomplete tool call to a complete tool call.

        Returns:
            The complete tool call.
        """
        return AssistantAIMessageContentToolCallPart(
            tool_call=self.tool_call.complete(),
            uid=self.uid,
        )


@dataclass
class AssistantAIMessageContentRefusalPart:
    """The content part of an assistant message that contains a refusal."""

    refusal: str
    """The refusal of the assistant message content part."""

    uid: str | None = None
    """The ID of the assistant message content part.

    This should be given by the AI provider.
    """

    type: Literal["refusal"] = "refusal"
    """The type of the assistant message content part. Always `"refusal"`."""

    def to_markdown(self) -> str:
        """Get the text of the refusal."""
        return f"### Refusal\n\n{self.refusal}"

    @property
    def all_text(self) -> str:
        """Get the text of the refusal."""
        return self.refusal


@dataclass
class IncompleteAssistantAIMessageContentRefusalPart(Addable):
    """The content part of an assistant message that contains a refusal."""

    refusal: str | None
    """The refusal of the assistant message content part."""

    uid: str | None = None
    """The ID of the assistant message content part.

    This should be given by the AI provider.
    """

    type: Literal["refusal"] = "refusal"
    """The type of the assistant message content part. Always `"refusal"`."""

    @override
    def __add__(self, other: Self | None) -> Self:
        if other is None:
            return self
        return type(self)(
            refusal=_merge_str_none_args(
                left=self.refusal,
                right=other.refusal,
                concatenate_if_equal=True,
            ),
            uid=_merge_str_none_args(
                left=self.uid,
                right=other.uid,
                concatenate_if_equal=False,
            ),
        )

    def complete(self) -> AssistantAIMessageContentRefusalPart:
        """Convert an incomplete refusal to a complete refusal.

        Returns:
            The complete refusal.
        """
        return AssistantAIMessageContentRefusalPart(
            refusal=self.refusal or "",
            uid=self.uid,
        )


@dataclass
class AssistantAIMessageContentReasoningPart:
    """The content part of an assistant message that contains reasoning."""

    reasoning: str
    """The reasoning of the assistant message content part."""

    uid: str | None = None
    """The ID of the assistant message content part.

    This should be given by the AI provider.
    """

    type: Literal["reasoning"] = "reasoning"
    """The type of the assistant message content part. Always `"reasoning"`."""

    def to_markdown(self) -> str:
        """Get the text of the reasoning."""
        return f"### Reasoning\n\n{self.reasoning}"

    @property
    def all_text(self) -> str:
        """Get the text of the reasoning."""
        return self.reasoning


@dataclass
class IncompleteAssistantAIMessageContentReasoningPart(Addable):
    """The content part of an assistant message that contains reasoning."""

    reasoning: str | None
    """The reasoning of the assistant message content part."""

    uid: str | None = None
    """The ID of the assistant message content part.

    This should be given by the AI provider.
    """

    type: Literal["reasoning"] = "reasoning"
    """The type of the assistant message content part. Always `"reasoning"`."""

    @override
    def __add__(self, other: Self | None) -> Self:
        if other is None:
            return self
        return type(self)(
            reasoning=_merge_str_none_args(
                left=self.reasoning,
                right=other.reasoning,
                concatenate_if_equal=True,
            ),
            uid=_merge_str_none_args(
                left=self.uid,
                right=other.uid,
                concatenate_if_equal=False,
            ),
        )

    def complete(self) -> AssistantAIMessageContentReasoningPart:
        """Convert an incomplete reasoning to a complete reasoning."""
        return AssistantAIMessageContentReasoningPart(
            reasoning=self.reasoning or "",
            uid=self.uid,
        )


AssistantAIMessageContentPart = (
    AssistantAIMessageContentTextPart
    | AssistantAIMessageContentToolCallPart
    | AssistantAIMessageContentRefusalPart
    | AssistantAIMessageContentReasoningPart
)
"""The content part of an assistant message.

While some AI providers might do it differently, we split up the content
of an assistant message into text and tool calls (and potentially other
content parts down the road).
"""

IncompleteAssistantAIMessageContentPart = (
    IncompleteAssistantAIMessageContentTextPart
    | IncompleteAssistantAIMessageContentToolCallPart
    | IncompleteAssistantAIMessageContentRefusalPart
    | IncompleteAssistantAIMessageContentReasoningPart
)
"""The content part of an assistant message when streaming.

This is the same as [`AssistantAIMessageContentPart`
][conatus.models.messages.AssistantAIMessageContentPart], but with laxer
requirements.
"""


@dataclass
class AssistantAIMessage:
    """Assistant message.

    This is the message returned by the AI.
    """

    content: list[AssistantAIMessageContentPart]
    """The content of the assistant message.

    See [`AssistantAIMessageContentPart`
    ][conatus.models.messages.AssistantAIMessageContentPart] for more
    information.
    """

    refusal: str | None
    """The refusal of the assistant message."""

    role: Literal["assistant"] = "assistant"
    """The role of the assistant message."""

    @property
    def tool_call_content_parts(
        self,
    ) -> list[AssistantAIMessageContentToolCallPart]:
        """Get all the tool calls content parts from the assistant message."""
        return [
            part
            for part in self.content
            if isinstance(part, AssistantAIMessageContentToolCallPart)
        ]

    @property
    def tool_call_content_parts_local_execution(
        self,
    ) -> list[AssistantAIMessageContentToolCallPart]:
        """Get all the tool calls requiring local execution."""
        return [
            part
            for part in self.tool_call_content_parts
            if part.tool_call.requires_local_execution
        ]

    @property
    def all_text(self) -> str:
        """Get all the text from the assistant message."""
        return "\n".join(
            part.all_text for part in self.content if part.all_text is not None
        )

    def to_markdown(self) -> str:
        """Get the text of the assistant message."""
        return (
            "## Assistant message\n\n"
            f"{'\n\n'.join(part.to_markdown() for part in self.content)}"
        )

    @classmethod
    def from_text(cls, text: str) -> Self:
        """Create an assistant message from a text.

        Args:
            text: The text to create the assistant message from.

        Returns:
            The assistant message.
        """
        return cls(
            content=[AssistantAIMessageContentTextPart(text=text)],
            refusal=None,
        )


@dataclass
class IncompleteAssistantAIMessage(Addable):
    """Incomplete assistant message."""

    content: Sequence[
        IncompleteAssistantAIMessageContentPart
        | AssistantAIMessageContentToolCallPart
    ] = field(default_factory=list)
    """The content of the incomplete assistant message."""

    refusal: str | None = None
    """The refusal of the incomplete assistant message."""

    role: Literal["assistant"] = "assistant"
    """The role of the incomplete assistant message."""

    def complete(self) -> AssistantAIMessage:
        """Convert an incomplete assistant message to a complete one.

        Returns:
            The complete assistant message.
        """
        return AssistantAIMessage(
            content=[part.complete() for part in self.content],
            refusal=self.refusal,
            role=self.role,
        )

    # NOTE: The criteria for a continuation are:
    # - Both messages are text parts -> True
    # - Both messages are tool calls:
    #   - The tool calls have the same index -> True
    #   - The tool calls have the same item id -> True
    #   - Otherwise -> False
    # - Otherwise -> False
    @staticmethod
    def _check_if_right_side_message_is_a_continuation(
        left_side_message: IncompleteAssistantAIMessageContentPart
        | AssistantAIMessageContentToolCallPart,
        right_side_message: IncompleteAssistantAIMessageContentPart
        | AssistantAIMessageContentToolCallPart,
    ) -> bool:
        # Doing this to make the code more readable
        text_part = IncompleteAssistantAIMessageContentTextPart
        tool_call_part = IncompleteAssistantAIMessageContentToolCallPart
        if isinstance(left_side_message, text_part) and isinstance(
            right_side_message, text_part
        ):
            return True
        if isinstance(left_side_message, tool_call_part) and isinstance(
            right_side_message, tool_call_part
        ):
            same_call_id = (
                left_side_message.tool_call.call_id
                == right_side_message.tool_call.call_id
            )
            same_uid = left_side_message.uid == right_side_message.uid
            right_is_new_id = (
                right_side_message.tool_call.call_id is None
                and left_side_message.tool_call.call_id is not None
            )
            return same_call_id or same_uid or right_is_new_id
        return False

    # NOTE: Here's the logic behind this code.
    # The first order of business is to check if we need to add a new
    # element to the `content` field. We do this with the
    # `_check_if_right_side_message_is_a_continuation` method.
    # Continuing with the left-right metaphor, what we pass to that method
    # is the most left-side content part of the right-side message:
    # [ 0 | 1 | 2 | 3 ] <> [ 0 | 1 ]
    #                       ^ This might be the one to merge with the 3
    # All other content parts are added as new elements to the `content`
    # field.
    @override
    def __add__(self, other: Self | None) -> Self:
        if other is None:
            return self
        is_continuation = (
            self._check_if_right_side_message_is_a_continuation(
                self.content[-1], other.content[0]
            )
            if len(self.content) > 0 and len(other.content) > 0
            else False
        )
        new_content = (
            [*self.content, *other.content]
            if not is_continuation
            else [
                *self.content[:-1],
                cast(
                    "IncompleteAssistantAIMessageContentPart",
                    self.content[-1] + other.content[0],  # type: ignore[operator] # pyright: ignore[reportOperatorIssue]
                ),
            ]
        )
        return type(self)(
            content=new_content,
            refusal=self.refusal,
            role=self.role,
        )

    @property
    def all_text(self) -> str | None:
        """Get all the text from the assistant message."""
        all_text: str | None = None
        for part in self.content:
            if isinstance(part, IncompleteAssistantAIMessageContentTextPart):
                if all_text is None and part.text is not None:
                    all_text = part.text
                elif all_text is not None and part.text is not None:
                    all_text += part.text
                elif all_text is not None and part.text is None:
                    all_text += ""
                else:
                    all_text = None
        return all_text

    @property
    def tool_call_content_parts(
        self,
    ) -> list[IncompleteAssistantAIMessageContentToolCallPart]:
        """Get all the tool calls from the assistant message."""
        return [
            part
            for part in self.content
            if isinstance(part, IncompleteAssistantAIMessageContentToolCallPart)
        ]

    @property
    def tool_call_content_parts_local_execution(
        self,
    ) -> list[IncompleteAssistantAIMessageContentToolCallPart]:
        """Get all the tool calls requiring local execution."""
        return [
            part
            for part in self.tool_call_content_parts
            if part.tool_call.requires_local_execution
        ]


@dataclass
class ToolResponseAIMessage:
    """Tool response message.

    This message should _not_ be returned by the AI. It is only used to
    indicate that the AI has called a tool. In general, you want to put this
    after the [`AssistantAIMessage`][conatus.models.messages.AssistantAIMessage]
    that called the tool.
    """

    content: str
    """The content of the tool message. (e.g. `{"success": true}`)"""

    tool_call_id: str | None
    """The tool call ID of the tool message."""

    role: Literal["tool"] = "tool"
    """The role of the tool message. Always `"tool"`."""

    def to_markdown(self) -> str:
        """Get the text of the tool response message.

        Returns:
            The text of the tool response message.
        """
        return f"## Tool response\n\n```json\n{self.content}\n```"

    @property
    def all_text(self) -> None:
        """Get the text of the tool response message."""
        return None


AIMessage = (
    DeveloperAIMessage
    | SystemAIMessage
    | UserAIMessage
    | AssistantAIMessage
    | ToolResponseAIMessage
)
"""Common interface for AI messages.

These are all the messages that can be sent to the AI. A list of these messages
should always be valid as a `messages` field for an AI provider.

Note that not all types of messages will be _returned_ by the AI, but only
[`AssistantAIMessage`][conatus.models.messages.AssistantAIMessage].
"""


@dataclass
class CompletionUsage(Addable):
    """Completion usage statistics.

    Note that you can add `CompletionUsage` instances together, which is
    useful for accumulating usage during streaming.
    """

    model_name: str | None = None
    """The model name of the completion usage."""

    prompt_tokens: int = 0
    """The prompt tokens of the completion usage."""

    completion_tokens: int = 0
    """The completion tokens of the completion usage."""

    total_tokens: int = 0
    """The total tokens of the completion usage."""

    extra_fields: dict[str, int] | None = None
    """Extra fields to store additional usage statistics.

    These fields need to be addable as well, and we assume that the default
    value is `0`.
    """

    usage_was_never_given: bool = True
    """Flag to indicate that the usage was never given.

    This is useful to indicate errors if the usage was not sent back by the
    AI provider.
    """

    @override
    def __add__(self, other: Self | None) -> Self:
        """Add a `CompletionUsage` and a `CompletionUsage`.

        Note that neither `self` nor `other` are modified.

        Args:
            other: The instance of `CompletionUsage`.

        Returns:
            (CompletionUsage): The instance of `CompletionUsage`
                that is the sum of the two.
        """
        if other is None:
            return self

        prompt_tokens = self.prompt_tokens + other.prompt_tokens
        completion_tokens = self.completion_tokens + other.completion_tokens
        total_tokens = self.total_tokens + other.total_tokens
        usage_was_never_given = (
            self.usage_was_never_given or other.usage_was_never_given
        )

        if self.extra_fields is None and other.extra_fields is None:
            extra_fields = None
        else:
            extra_fields = (
                self.extra_fields.copy()
                if self.extra_fields is not None
                else {}
            )
            if other.extra_fields is not None:
                for field, value in other.extra_fields.items():
                    extra_fields[field] = extra_fields.get(field, 0) + value

        return type(self)(
            model_name=self.model_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            extra_fields=extra_fields,
            usage_was_never_given=usage_was_never_given,
        )

    @property
    def cost(self) -> float:
        """Get the price of the completion usage."""
        if self.model_name is None:
            return -1
        if self.model_name not in prices_dict:
            return -1
        prices = prices_dict[self.model_name]
        return (
            prices["prompt_1m"] * self.prompt_tokens / 1_000_000
            + prices["completion_1m"] * self.completion_tokens / 1_000_000
        )


@dataclass
class AIToolSpecification:
    """Tool specification to be passed to the AI."""

    name: str
    """The name of the tool."""

    json_schema_pydantic_model: ModelMetaclass
    """The JSON schema of the tool, which is a Pydantic model."""


class AIPrompt:
    """Standardized structure for the AI prompt.

    To facilitate its usage, you can initialize it with just a string (which
    will be interpreted as a user prompt), optionally with a list of
    [`Action`][conatus.actions.Action] instances, and/or a list of
    [`AIToolSpecification`][conatus.models.messages.AIToolSpecification]
    instances. Look at the documentation below for more information.

    You can also initialize it like a dataclass, with the following fields:

    1. `messages`: A list of [`AIMessage`][conatus.models.messages.AIMessage]
       instances.
    2. `tools`: A list of [`AIToolSpecification`
        ][conatus.models.messages.AIToolSpecification] instances.

    If you do it that way, however, you need to ensure that the following
    conditions are met:

    * The system / developer prompt needs to be in the [`messages`
      ][conatus.models.messages.AIPrompt.messages] field, as it will be
      retrieved from there.
    * Most AI providers require a [`ToolResponseAIMessage`
      ][conatus.models.messages.ToolResponseAIMessage] to be present after every
      time the AI calls a tool.
    * The [`tools`][conatus.models.messages.AIPrompt.tools] field is optional,
      but if provided, it needs to be a list of [`AIToolSpecification`
      ][conatus.models.messages.AIToolSpecification], which requires a
      [`json_schema_pydantic_model`][conatus.models.messages.AIToolSpecification.json_schema_pydantic_model]
      to be provided. That last property needs to be a Pydantic model _class_,
      not an instance. In general, your safest bet is to use the [`action`
      ][conatus.actions.action] decorator over your function, and then
      retrieve the Pydantic model from the [`json_schema_pydantic_model`
      ][conatus.actions.action.Action.json_schema_pydantic_model] property.

    Note also the [`maybe_developer_prompt`
    ][conatus.models.messages.AIPrompt.maybe_developer_prompt] property,
    which concatenates all the developer (or system) messages and returns the
    result.
    """

    messages: Iterable[AIMessage]
    """The messages for the AI prompt."""

    tools: Iterable[AIToolSpecification] | None
    """The tools for the AI prompt."""

    @overload
    def __init__(
        self,
        user_prompt: None = None,
        *,
        messages: Iterable[AIMessage],
        developer_prompt: None = None,
        tools: Iterable[AIToolSpecification] | None = None,
        actions: None = None,
    ) -> None: ...

    @overload
    def __init__(
        self,
        user_prompt: str,
        *,
        messages: None = None,
        developer_prompt: str | None = None,
        tools: Iterable[AIToolSpecification] | None = None,
        actions: None = None,
    ) -> None: ...

    @overload
    def __init__(
        self,
        user_prompt: str,
        *,
        messages: None = None,
        developer_prompt: str | None = None,
        tools: None = None,
        actions: Iterable[Action] | None = None,
    ) -> None: ...

    @overload
    def __init__(self) -> None: ...

    def __init__(
        self,
        user_prompt: str | None = None,
        *,
        messages: Iterable[AIMessage] | None = None,
        developer_prompt: str | None = None,
        tools: Iterable[AIToolSpecification] | None = None,
        actions: Iterable[Action] | None = None,
    ) -> None:
        """Initialize the AI prompt.

        There are three ways to initialize the AI prompt:

        1. Explicitly pass `messages` and `tools`. This is the "canonical"
            way to initialize the AI prompt, since it mirrors the attributes
            of this class.
        2. Pass a string message, and optionally either a list of [`Action`
            ][conatus.actions.Action] instances, or a list of
            [`AIToolSpecification`
            ][conatus.models.messages.AIToolSpecification] instances. (The
            former will be converted to the latter.) A developer prompt
            can also be passed in the `developer_prompt` argument.

        # Examples

        ## Initialize from a simple string

        ```python
        from conatus.models import OpenAIModel
        from conatus.models.messages import AIPrompt

        prompt = AIPrompt(
            "What did Kurt Gödel say about the US Constitution?"
        )
        # And now you can do something like this:
        # response = OpenAIModel().call(prompt)
        ```

        ## Initialize from a list of messages

        ```python
        from conatus.models import OpenAIModel
        from conatus.models.messages import (
            AIPrompt,
            SystemAIMessage,
            UserAIMessage,
            AssistantAIMessage,
        )

        prompt = AIPrompt(
            messages=[
                SystemAIMessage(content="You answer very tersely."),
                UserAIMessage(content="quick, give me a number"),
                AssistantAIMessage(content="1234"),
            ]
        )
        # and now you can do something like this:
        # response = OpenAIModel().call(prompt)
        ```

        ## Initialize from a list of actions

        ```python
        from conatus import action
        from conatus.models.messages import AIPrompt

        @action
        def add_two_numbers(a: int, b: int) -> int:
            return a + b

        prompt = AIPrompt(
            user_prompt="what is the sum of 2222 and 3828?",
            developer_prompt="Use the tools if necessary",
            actions=[add_two_numbers],
        )

        # and now you can do something like this:
        # response = OpenAIModel().call(prompt)
        ```

        Args:
            user_prompt: The user prompt.
            messages: The messages.
            developer_prompt: The developer prompt.
            tools: The tools.
            actions: The actions.

        Raises:
            ValueError: If both a prompt and a list of messages are passed,
                if neither a prompt nor a list of messages are passed, or if
                both a list of actions and a list of tools are passed.
        """
        # Disambiguate between prompt and messages
        if user_prompt is not None and messages is not None:
            msg = (
                "Cannot pass both a prompt and a list of messages. Please pass "
                "either a list of messages, or a prompt, but not both."
            )
            raise ValueError(msg)
        if user_prompt is not None:
            messages = [UserAIMessage(content=user_prompt, role="user")]
            if developer_prompt is not None:
                messages = [
                    DeveloperAIMessage(
                        content=developer_prompt, role="developer"
                    ),
                    *messages,
                ]
        messages = messages or cast("Iterable[AIMessage]", [])

        # Disambiguate between actions and tools
        if actions is not None and tools is not None:
            msg = (
                "Cannot pass both a list of actions and a list of tools. Please"
                " pass either a list of actions, or a list of tools, but not "
                "both."
            )
            raise ValueError(msg)
        if actions is not None:
            tools = [
                AIToolSpecification(
                    name=action.name,
                    json_schema_pydantic_model=(
                        action.json_schema_pydantic_model
                    ),
                )
                for action in actions
            ]
        self.messages = messages
        self.tools = tools

    @property
    def maybe_developer_prompt(self) -> str | None:
        """The developer (or system) prompt for the AI prompt.

        We concatenate all the developer (or system) messages and return the
        result.

        Returns:
            The developer (or system) prompt for the AI prompt, or `None` if it
                is not present.
        """
        developer_prompts: list[str] = [
            message.content
            for message in self.messages
            if isinstance(message, DeveloperAIMessage | SystemAIMessage)
        ]
        return (
            "\n".join(developer_prompts) if len(developer_prompts) > 0 else None
        )

    @property
    def all_text(self) -> str:
        """Get all the text from the AI prompt.

        Returns:
            The text from the AI prompt.
        """
        return "\n".join(
            message.all_text
            for message in self.messages
            if message.all_text is not None
        )

    def to_markdown(self) -> str:
        """Get the text of the AI prompt."""
        return (
            "# AI prompt\n\n"
            f"{'\n\n'.join(message.to_markdown() for message in self.messages)}"
        )


FinishReasons = Literal[
    "stop",
    "length",
    "tool_calls",
    "content_filter",
]
"""Possible reasons for a model to finish generating tokens.

The precise wording varies from provider to provider, so this is meant to be
a common interface.
"""


@dataclass
class AIResponse:
    """Base structure for the AI response.

    This is the data structure meant for later processing.

    Note the [`new_conversation_history`
    ][conatus.models.messages.AIResponse.new_conversation_history] method,
    which adds the [`message_received`
    ][conatus.models.messages.AIResponse.message_received] to the
    [`messages_sent`][conatus.models.messages.AIResponse.messages_sent]
    field.
    """

    messages_sent: Iterable[AIMessage]
    """The messages sent to the AI.

    This is the same as the [`messages`
    ][conatus.models.messages.AIPrompt.messages] field in the [`AIPrompt`
    ][conatus.models.messages.AIPrompt] that was used to create the response.
    This is purely a convenience property.
    """

    message_received: AssistantAIMessage
    """The message received from the AI.

    Note that, for now, we only pick one 'choice' from the AI response. Some
    APIs offer the ability to look at multiple choices, but we do not support
    that yet.
    """

    finish_reason: FinishReasons | None = None
    """The reason the model stopped generating tokens."""

    usage: CompletionUsage | None = None
    """The usage statistics of the AI response."""

    uid: str | None = None
    """The unique identifier of the AI response, as given by the AI provider."""

    def _tool_calls(
        self,
        *,
        only_local_execution: bool = False,
    ) -> list[tuple[str, dict[str, JSONType]]]:
        """Get all the tool calls from the assistant message.

        Args:
            only_local_execution: Whether to only include tool calls that
                require local execution.

        Returns:
            The tool calls.
        """
        tool_call_content_parts = (
            self.message_received.tool_call_content_parts
            if not only_local_execution
            else self.message_received.tool_call_content_parts_local_execution
        )
        return [
            (
                tool_call_content_part.tool_call.name,
                cast(
                    "dict[str, JSONType]",
                    tool_call_content_part.tool_call.arguments_as_dict,
                ),
            )
            for tool_call_content_part in tool_call_content_parts
        ]

    @property
    def tool_calls(self) -> list[tuple[str, dict[str, JSONType]]]:
        """Get all the tool calls from the assistant message.

        This is different from the `tool_call_content_parts` property,
        which is implemented in some of our subclasses, and which returns all
        the tool calls in our internal representation. This instead returns
        each tool call under the format `(tool_name, {arg_name: arg_value})`.

        Returns:
            The tool calls.
        """
        return self._tool_calls()

    @property
    def tool_call_content_parts_local_execution(
        self,
    ) -> list[tuple[str, dict[str, JSONType]]]:
        """Get all the tool calls requiring local execution.

        This is different from the `tool_call_content_parts` property, which
        returns all the tool calls in our internal representation. This instead
        returns each tool call under the format
        `(tool_name, {arg_name: arg_value})`.

        Returns:
            The tool calls.
        """
        return self._tool_calls(only_local_execution=True)

    @property
    def code_snippets(self) -> list[str]:
        """Get all the code snippets from the assistant message.

        We filter out the code snippets that are not Python (we do assume
        that if the language is not specified, it is Python).

        Returns:
            The code snippets.
        """
        code_snippets = extract_code_blocks(
            markdown_text=self.message_received.all_text or ""
        )
        return [
            code
            for language, code in code_snippets
            if language in {"python", "py", "python3", "py3", ""}
        ]

    def new_conversation_history(
        self,
        *,
        add_tool_response_if_tool_call: bool = False,
    ) -> Iterable[AIMessage]:
        """Generate a new conversation history.

        Convenience method that adds the [`message_received`
        ][conatus.models.messages.AIResponse.message_received] to the
        [`messages_sent`][conatus.models.messages.AIResponse.messages_sent]
        field.

        If you want to add a [`ToolResponseAIMessage`
        ][conatus.models.messages.ToolResponseAIMessage] after the
        [`message_received`
        ][conatus.models.messages.AIResponse.message_received]
        if the AI called a tool, you can set the
        `add_tool_response_if_tool_call` argument to `True`.

        Args:
            add_tool_response_if_tool_call (bool): If set to `True`, and
                if the AI called a tool in the last message, we will add an
                [`ToolResponseAIMessage`
                ][conatus.models.messages.ToolResponseAIMessage] with
                content `{"success": true}` at the end of the new conversation
                history.

        Returns:
            The new conversation history.
        """
        tool_response_messages: list[ToolResponseAIMessage] = []
        if add_tool_response_if_tool_call:
            tool_response_messages.extend(
                ToolResponseAIMessage(
                    content='{"success": true}',
                    tool_call_id=part.tool_call.call_id,
                )
                for part in self.message_received.content
                if isinstance(part, AssistantAIMessageContentToolCallPart)
            )
        return [
            *self.messages_sent,
            self.message_received,
            *tool_response_messages,
        ]

    @property
    def all_text(self) -> str | None:
        """Get all the text from the assistant message.

        Returns:
            The text from the assistant message.
        """
        return self.message_received.all_text

    @property
    def cost(self) -> float:
        """Get the cost of the AI response.

        Note that if we cannot retrieve the total cost (for whatever reason),
        we return `-1`.
        """
        return self.usage.cost if self.usage else -1

    def to_markdown(self) -> str:
        """Get the text of the AI response.

        Returns:
            The text of the AI response.
        """
        return (
            "# Messages sent\n\n"
            + "\n\n".join(
                message.to_markdown() for message in self.messages_sent
            )
            + "\n\n"
            + "# Message received\n\n"
            + self.message_received.to_markdown()
        )


@dataclass
class MockAIResponse(AIResponse):
    """A mock AI response."""

    def __init__(
        self,
        text: str | None = None,
        tool_calls: list[tuple[str, dict[str, JSONType]]] | None = None,
    ) -> None:
        """Initialize the mock AI response.

        Args:
            text: The text of the AI response.
            tool_calls: The tool calls of the AI response.
        """
        content: list[AssistantAIMessageContentPart] = []
        if text is not None:
            content.append(AssistantAIMessageContentTextPart(text=text))
        if tool_calls is not None:
            content.extend(
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        name=tool_call[0],
                        returned_arguments=cast(
                            "dict[str, ParamType]", tool_call[1]
                        ),
                        call_id="0",
                        type="function",
                    ),
                )
                for tool_call in tool_calls
            )
        super().__init__(
            messages_sent=[],
            message_received=AssistantAIMessage(
                content=content,
                refusal=None,
            ),
        )


@dataclass
class IncompleteAIResponse(Addable):
    """An incomplete AI response."""

    messages_sent: Iterable[AIMessage] = field(default_factory=list)
    """The messages sent to the AI."""

    message_received: IncompleteAssistantAIMessage = field(
        default_factory=IncompleteAssistantAIMessage,
    )
    """The message received from the AI."""

    finish_reason: FinishReasons | None = None
    """The reason the model stopped generating tokens."""

    usage: CompletionUsage | None = None
    """The usage statistics of the AI response."""

    uid: str | None = None
    """The unique identifier of the AI response."""

    @override
    def __add__(self, other: Self | None) -> Self:
        """Add an incomplete AI response to another incomplete AI response.

        Args:
            other: The other incomplete AI response.

        Returns:
            The sum of the two incomplete AI responses.
        """
        if other is None:
            return self
        return type(self)(
            messages_sent=self.messages_sent,
            message_received=self.message_received + other.message_received,
            finish_reason=self.finish_reason or other.finish_reason,
            usage=(
                self.usage
                if other.usage is None
                else other.usage
                if self.usage is None
                else self.usage + other.usage
            ),
        )

    def complete(self) -> AIResponse:
        """Complete the incomplete AI response.

        Returns:
            The complete AI response.
        """
        return AIResponse(
            messages_sent=self.messages_sent,
            message_received=self.message_received.complete(),
            finish_reason=self.finish_reason,
            usage=self.usage,
        )
