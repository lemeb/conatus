"""This module contains the classes for the content parts of the AI messages."""
# ruff: noqa: DOC201
# Fine to override __add__ with the subtype
# pyright: reportIncompatibleMethodOverride=false

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Literal

from conatus.models.inputs_outputs.common import Incomplete, merge_str_none_args
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
    ComputerUseAction,
    IncompleteAIToolCall,
)

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]


@dataclass(frozen=True)
class UserAIMessageContentTextPart:
    """The content part of a user message that contains text.

    Attributes:
        text: The text of the user message content part.
        type: The type of the user message content part. Always `"text"`.
        linked_to_image: Whether the text content part is linked to an image.
            This is useful when removing content parts from a message to make
            it compatible with an AI model that does not support images; that
            way, you ensure that you don't have dangling text parts that make
            no sense on their own.
    """

    text: str
    type: Literal["text"] = "text"
    linked_to_image: bool = False

    def to_markdown(self) -> str:
        """Get the text of the user message content part."""
        return f"### User message content part\n\n{self.text}"

    @property
    def all_text(self) -> str:
        """Get the text of the user message content part."""
        return self.text


@dataclass(frozen=True)
class UserAIMessageContentImagePart:
    """The content part of a user message that contains an image.

    Attributes:
        image_data: The URL of the image or the base64 encoded image data.
        is_base64: Whether the image is base64 encoded. <br/> If `True`, the
            `image_data` field is the base64 encoded image data. <br/> If
            `False`, the `image_data` field is the URL of the image. <br/>
            Note that URL retrieval is only supported by OpenAI.
        detail: The detail level of the image. <br/> Only supported by OpenAI.
            <br/> Learn more in the [OpenAI Vision guide](https://platform.openai.com/docs/guides/vision#low-or-high-fidelity-image-understanding).
        type: The type of the user message content part. Always `"image"`.
    """

    image_data: str
    is_base64: bool
    detail: Literal["auto", "low", "high"] | None = "auto"
    type: Literal["image"] = "image"

    def to_markdown(self) -> str:
        """Get the text of the user message content part."""
        max_size = 100
        img_repr = (
            f"{self.image_data[:max_size]} (truncated)"
            if self.is_base64 and len(self.image_data) > max_size
            else self.image_data
        )
        return (
            "### User message image content part\n\n"
            + (
                "This image is a URL."
                if not self.is_base64
                else "This image is base64 encoded."
            )
            + f"\n{img_repr}"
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


@dataclass(frozen=True)
class AssistantAIMessageContentTextPart:
    """The content part of an assistant message that contains text.

    Attributes:
        text: The text of the assistant message content part.
        uid: The ID of the assistant message content part. <br/> This should be
            given by the AI provider.
        type: The type of the assistant message content part. Always `"text"`.
    """

    text: str
    uid: str | None = None
    type: Literal["text"] = "text"

    def to_markdown(self) -> str:
        """Get the text of the assistant message content part."""
        return f"### Text\n\n{self.text}"

    @property
    def all_text(self) -> str:
        """Get the text of the assistant message content part."""
        return self.text

    @property
    def all_text_including_reasoning(self) -> str:
        """Get the text of the assistant message content part."""
        return self.text


@dataclass(frozen=True)
class IncompleteAssistantAIMessageContentTextPart(
    Incomplete[AssistantAIMessageContentTextPart]
):
    """The content part of an assistant message that contains text.

    Attributes:
        text: The text of the assistant message content part.
        uid: The ID of the assistant message content part. <br/> This should be
            given by the AI provider.
        type: The type of the assistant message content part. Always `"text"`.
    """

    text: str | None = None
    uid: str | None = None
    type: Literal["text"] = "text"

    @override
    def __add__(self, other: Self | None) -> Self:
        if other is None:
            return self
        return type(self)(
            text=merge_str_none_args(
                left=self.text,
                right=other.text,
                concatenate_if_equal=True,
            ),
            uid=merge_str_none_args(
                left=self.uid,
                right=other.uid,
                concatenate_if_equal=False,
            ),
        )

    @override
    def complete(self) -> AssistantAIMessageContentTextPart:
        """Convert an incomplete text part to a complete text part.

        Returns:
            The complete text part.
        """
        return AssistantAIMessageContentTextPart(
            text=self.text or "",
            uid=self.uid,
        )


@dataclass(frozen=True)
class AssistantAIMessageContentToolCallPart:
    """The content part of an assistant message that contains a tool call.

    Attributes:
        tool_call: The tool call of the assistant message content part.
        uid: The ID of the assistant message content part. <br/> This should be
            given by the AI provider.
        type: The type of the assistant message content part. Always
            `"tool_call"`.
    """

    tool_call: AIToolCall | ComputerUseAction
    uid: str | None = None
    type: Literal["tool_call"] = "tool_call"

    def to_markdown(self) -> str:
        """Get the text of the tool call."""
        if isinstance(self.tool_call, AIToolCall):
            requires_local_execution = self.tool_call.requires_local_execution
            name = self.tool_call.name
        else:
            requires_local_execution = True
            name = '"computer_use"'
        arguments_as_str = self.tool_call.arguments_as_str

        return (
            "### Tool call"
            + (
                " (executed server-side)"
                if not requires_local_execution
                else ""
            )
            + "\n\n"
            + f"Name: {name}\n"
            + f"Arguments: {arguments_as_str}\n"
            + f"Tool call ID: {self.tool_call.call_id}\n"
            + f"UID: {self.uid}"
        )

    @property
    def all_text(self) -> None:
        """Get the text of the tool call."""
        return None

    @property
    def all_text_including_reasoning(self) -> None:
        """Get the text of the tool call."""
        return None

    def complete(self) -> Self:
        """Convert an incomplete tool call to a complete tool call.

        In our case, we don't need to do anything.

        Returns:
            The complete tool call.
        """
        return self


@dataclass(frozen=True)
class IncompleteAssistantAIMessageContentToolCallPart(
    Incomplete[AssistantAIMessageContentToolCallPart]
):
    """The content part of an assistant message that contains a tool call.

    Attributes:
        tool_call: The tool call of the assistant message content part.
        uid: The ID of the assistant message content part. <br/> This should be
            given by the AI provider.
        type: The type of the assistant message content part. Always
            `"tool_call"`.
    """

    tool_call: IncompleteAIToolCall
    uid: str | None = None
    type: Literal["tool_call"] = "tool_call"

    @override
    def __add__(self, other: Self | None) -> Self:
        if other is None:
            return self
        return type(self)(
            tool_call=self.tool_call + other.tool_call,
            uid=merge_str_none_args(
                left=self.uid,
                right=other.uid,
                concatenate_if_equal=False,
            ),
        )

    @override
    def complete(self) -> AssistantAIMessageContentToolCallPart:
        """Convert an incomplete tool call to a complete tool call.

        Returns:
            The complete tool call.
        """
        return AssistantAIMessageContentToolCallPart(
            tool_call=self.tool_call.complete(),
            uid=self.uid,
        )


@dataclass(frozen=True)
class AssistantAIMessageContentRefusalPart:
    """The content part of an assistant message that contains a refusal.

    Attributes:
        refusal: The refusal of the assistant message content part.
        uid: The ID of the assistant message content part. <br/> This should be
            given by the AI provider.
        type: The type of the assistant message content part. Always
            `"refusal"`.
    """

    refusal: str
    uid: str | None = None
    type: Literal["refusal"] = "refusal"

    def to_markdown(self) -> str:
        """Get the text of the refusal."""
        return f"### Refusal\n\n{self.refusal}"

    @property
    def all_text(self) -> str:
        """Get the text of the refusal."""
        return self.refusal

    @property
    def all_text_including_reasoning(self) -> str:
        """Get the text of the refusal."""
        return self.refusal


@dataclass(frozen=True)
class IncompleteAssistantAIMessageContentRefusalPart(
    Incomplete[AssistantAIMessageContentRefusalPart]
):
    """The content part of an assistant message that contains a refusal.

    Attributes:
        refusal: The refusal of the assistant message content part.
        uid: The ID of the assistant message content part. <br/> This should be
            given by the AI provider.
        type: The type of the assistant message content part. Always
            `"refusal"`.
    """

    refusal: str | None
    uid: str | None = None
    type: Literal["refusal"] = "refusal"

    @override
    def __add__(self, other: Self | None) -> Self:
        if other is None:
            return self
        return type(self)(
            refusal=merge_str_none_args(
                left=self.refusal,
                right=other.refusal,
                concatenate_if_equal=True,
            ),
            uid=merge_str_none_args(
                left=self.uid,
                right=other.uid,
                concatenate_if_equal=False,
            ),
        )

    @override
    def complete(self) -> AssistantAIMessageContentRefusalPart:
        """Convert an incomplete refusal to a complete refusal.

        Returns:
            The complete refusal.
        """
        return AssistantAIMessageContentRefusalPart(
            refusal=self.refusal or "",
            uid=self.uid,
        )


@dataclass(frozen=True)
class AssistantAIMessageContentReasoningPart:
    """The content part of an assistant message that contains reasoning.

    Attributes:
        reasoning: The reasoning of the assistant message content part.
        uid: The ID of the assistant message content part. <br/> This should be
            given by the AI provider.
        is_redacted: Whether the reasoning is redacted. Supported by Anthropic.
        model_name: The name of the model that produced the reasoning. This is
            important when switching between models.
        index: The index of the assistant message content part. <br/> This is
            useful when streaming. Supported by Anthropic and OpenAI.
        type: The type of the assistant message content part. Always
            `"reasoning"`.
    """

    reasoning: str
    uid: str | None = None
    is_redacted: bool = False
    model_name: str | None = None
    index: int | None = None
    type: Literal["reasoning"] = "reasoning"

    def to_markdown(self) -> str:
        """Get the text of the reasoning."""
        return f"### Reasoning\n\n{self.reasoning}"

    @property
    def all_text(self) -> None:
        """Get the text of the reasoning.

        By default, we don't include the reasoning in the text.
        """
        return None

    @property
    def all_text_including_reasoning(self) -> str:
        """Get the text of the reasoning.

        By default, we don't include the reasoning in the text.
        """
        return self.reasoning


@dataclass(frozen=True)
class IncompleteAssistantAIMessageContentReasoningPart(
    Incomplete[AssistantAIMessageContentReasoningPart]
):
    """The content part of an assistant message that contains reasoning.

    Attributes:
        reasoning: The reasoning of the assistant message content part.
        uid: The ID of the assistant message content part. <br/> This should be
            given by the AI provider.
        is_redacted: Whether the reasoning is redacted. Supported by Anthropic.
        model_name: The name of the model that produced the reasoning. This is
            important when switching between models.
        index: The index of the assistant message content part. <br/> This is
            useful when streaming. Supported by Anthropic and OpenAI.
        type: The type of the assistant message content part. Always
            `"reasoning"`.
    """

    reasoning: str | None
    uid: str | None = None
    is_redacted: bool = False
    model_name: str | None = None
    index: int | None = None
    type: Literal["reasoning"] = "reasoning"

    @override
    def __add__(self, other: Self | None) -> Self:
        if other is None:
            return self
        if self.index is None or other.index is None:
            pass
        elif self.index != other.index:
            msg = f"Index mismatch: {self.index} != {other.index}"
            raise ValueError(msg)
        return type(self)(
            reasoning=merge_str_none_args(
                left=self.reasoning,
                right=other.reasoning,
                concatenate_if_equal=True,
            ),
            uid=merge_str_none_args(
                left=self.uid,
                right=other.uid,
                concatenate_if_equal=False,
            ),
            is_redacted=self.is_redacted,
            model_name=merge_str_none_args(
                left=self.model_name,
                right=other.model_name,
                concatenate_if_equal=False,
            ),
            index=self.index,
        )

    @override
    def complete(self) -> AssistantAIMessageContentReasoningPart:
        """Convert an incomplete reasoning to a complete reasoning."""
        return AssistantAIMessageContentReasoningPart(
            reasoning=self.reasoning or "",
            uid=self.uid,
            is_redacted=self.is_redacted,
            model_name=self.model_name,
            index=self.index,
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
][conatus.models.inputs_outputs.content_parts.AssistantAIMessageContentPart],
but with laxer requirements.
"""
