"""This module contains the classes for the messages of the AI models."""
# ruff: noqa: DOC201
# Fine to override __add__ with the subtype
# pyright: reportIncompatibleMethodOverride=false

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Literal, cast

from conatus.models.inputs_outputs.common import Incomplete
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    IncompleteAssistantAIMessageContentPart,
    IncompleteAssistantAIMessageContentReasoningPart,
    IncompleteAssistantAIMessageContentTextPart,
    IncompleteAssistantAIMessageContentToolCallPart,
    UserAIMessageContentPart,
)

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections.abc import Iterable

    from conatus_common.common_types import JSONType


@dataclass(frozen=True)
class SystemAIMessage:
    """System message / prompt.

    Note that some AI providers call this a "developer message". AI provider
    classes will need to operate the distinction between system messages and
    developer messages.

    Attributes:
        content: The content of the system message.
        role: The role of the system message. Always `"system"`.
    """

    content: str
    role: Literal["system"] = "system"

    def to_markdown(self) -> str:
        """Get the text of the system message."""
        return f"## System message\n\n{self.content}"

    @property
    def all_text(self) -> str:
        """Get the text of the system message."""
        return self.content


@dataclass(frozen=True)
class UserAIMessage:
    """User message.

    Attributes:
        content: The content of the user message. Can be a string or an
            iterable of [`UserAIMessageContentPart`
            ][conatus.models.inputs_outputs.content_parts.UserAIMessageContentPart]
            instances.
        role: The role of the user message. Always `"user"`.
    """

    content: str | Iterable[UserAIMessageContentPart]
    role: Literal["user"] = "user"

    @property
    def all_text(self) -> str:
        """Get the text of the user message."""
        if isinstance(self.content, str):
            return self.content
        return "\n".join(part.all_text for part in self.content)

    def to_markdown(self) -> str:
        """Get the text of the user message."""
        return "## User message\n\n" + (
            "\n\n".join(part.to_markdown() for part in self.content)
            if not isinstance(self.content, str)
            else self.content
        )

    @override
    def __hash__(self) -> int:
        """Hash a user message."""
        h = 0
        for part in self.content:
            h ^= hash(part)
        return h


@dataclass(frozen=True)
class AssistantAIMessage:
    """Assistant message.

    This is the message returned by the AI, although it can be passed as an
    input to show a conversation history.

    Attributes:
        content: The content of the assistant message. See
            [`AssistantAIMessageContentPart`][conatus.models.inputs_outputs.content_parts.AssistantAIMessageContentPart]
            for more information.
        refusal: The refusal of the assistant message.
        role: The role of the assistant message. Always `"assistant"`.
    """

    content: list[AssistantAIMessageContentPart]
    refusal: str | None = None
    role: Literal["assistant"] = "assistant"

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
        """Get all the text from the assistant message, without reasoning."""
        return "\n".join(
            part.all_text for part in self.content if part.all_text is not None
        )

    @property
    def all_text_including_reasoning(self) -> str:
        """Get all the text from the assistant message, including reasoning."""
        return "\n".join(
            part.all_text_including_reasoning
            for part in self.content
            if part.all_text_including_reasoning is not None
        )

    def to_markdown(self) -> str:
        """Get the text of the assistant message."""
        return "## Assistant message\n\n" + "\n\n".join(
            part.to_markdown() for part in self.content
        )

    @classmethod
    def from_text(cls, text: str) -> Self:
        """Create an assistant message from a text.

        # Example

        ```python
        from conatus.models.inputs_outputs.messages import AssistantAIMessage

        msg = AssistantAIMessage.from_text("Sure, will do!")
        assert msg.all_text == "Sure, will do!"
        ```

        Args:
            text: The text to create the assistant message from.

        Returns:
            The assistant message.
        """
        return cls(
            content=[AssistantAIMessageContentTextPart(text=text)],
            refusal=None,
        )

    @override
    def __hash__(self) -> int:
        """Hash an assistant message.

        We hash the content and the refusal.

        Returns:
            The hash of the assistant message.
        """
        h = 0
        for part in self.content:
            h ^= hash(part)
        h ^= hash(self.refusal)
        return h


@dataclass(frozen=True)
class IncompleteAssistantAIMessage(Incomplete[AssistantAIMessage]):
    """Incomplete assistant message.

    This is a helper class to help with the addition of assistant messages:
    - You can add them to other assistant messages
    - If you want to finish an incomplete assistant message, you can use the
      [`complete`][conatus.models.inputs_outputs.messages.IncompleteAssistantAIMessage.complete]
      method.

    Attributes:
        content: The content of the incomplete assistant message.
        refusal: The refusal of the incomplete assistant message.
        role: The role of the incomplete assistant message. Always
            `"assistant"`.
    """

    content: list[
        IncompleteAssistantAIMessageContentPart
        | AssistantAIMessageContentToolCallPart
    ] = field(default_factory=list)
    refusal: str | None = None
    role: Literal["assistant"] = "assistant"

    @override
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
    def _check_if_right_side_message_is_a_continuation(  # noqa: PLR0911
        left_side_message: IncompleteAssistantAIMessageContentPart
        | AssistantAIMessageContentToolCallPart,
        right_side_message: IncompleteAssistantAIMessageContentPart
        | AssistantAIMessageContentToolCallPart,
    ) -> bool:
        # Doing this to make the code more readable
        text_part = IncompleteAssistantAIMessageContentTextPart
        reasoning_part = IncompleteAssistantAIMessageContentReasoningPart
        tool_call_part = IncompleteAssistantAIMessageContentToolCallPart
        if isinstance(left_side_message, text_part) and isinstance(
            right_side_message, text_part
        ):
            return True
        if isinstance(left_side_message, reasoning_part) and isinstance(
            right_side_message, reasoning_part
        ):
            lhs_idx = left_side_message.index
            rhs_idx = right_side_message.index
            lhs_idx_none, rhs_idx_none = lhs_idx is None, rhs_idx is None
            if lhs_idx_none or rhs_idx_none:
                return True
            return lhs_idx == rhs_idx
        if isinstance(left_side_message, tool_call_part) and isinstance(
            right_side_message, tool_call_part
        ):
            lhs_cid = left_side_message.tool_call.call_id
            rhs_cid = right_side_message.tool_call.call_id
            lhs_uid = left_side_message.uid
            rhs_uid = right_side_message.uid

            lhs_cid_none, rhs_cid_none = lhs_cid is None, rhs_cid is None
            lhs_uid_none, rhs_uid_none = lhs_uid is None, rhs_uid is None

            # If the right side message has no uid or call id, it is a
            # continuation of the left side message.
            if rhs_uid_none and rhs_cid_none:
                return True

            # Conversely, at this point, if the left side message has no uid or
            # call id, it is not a continuation of the right side message.
            if lhs_uid_none and lhs_cid_none:
                return False

            # If both messages have non-null uids, it is a continuation of the
            # left side message if the uids are the same. Otherwise, it is not
            # a continuation.
            if (not lhs_uid_none) and (not rhs_uid_none):
                return lhs_uid == rhs_uid

            # Same logic for call ids.
            if (not lhs_cid_none) and (not rhs_cid_none):
                return lhs_cid == rhs_cid

            # At this point, either the left side message has a uid and the
            # right side message has a call id, or the left side message has a
            # call id and the right side message has a uid.
            # Because uid takes precedence over call id, we treat as a
            # continuation if the right side message has no uid, and as a new
            # tool call if the right side message has a uid.
            return rhs_uid_none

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
            elif isinstance(
                part, IncompleteAssistantAIMessageContentReasoningPart
            ):
                if all_text is None and part.reasoning is not None:
                    all_text = "<thinking>" + part.reasoning + "</thinking>\n"
                elif all_text is not None and part.reasoning is not None:
                    all_text += (
                        "\n<thinking>: " + part.reasoning + "</thinking>\n"
                    )
                elif all_text is not None and part.reasoning is None:
                    all_text += ""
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


@dataclass(frozen=True)
class ToolResponseAIMessage:
    """Tool response message.

    This message should _not_ be returned by the AI. It is only used to
    indicate that the AI has called a tool. In general, you want to put this
    after the [`AssistantAIMessage`
    ][conatus.models.inputs_outputs.messages.AssistantAIMessage]
    that called the tool.

    Attributes:
        content: The content of the tool response message.
        tool_name: The name of the tool that was called.
        tool_call_id: The tool call ID of the tool response message.
        role: The role of the tool response message. Always `"tool"`.
        for_computer_use: Whether the tool response is for computer use. Some
            providers demand a different format for computer use mode.
        modified_variables: The variables that were modified by the tool, if
            any.
        success: Whether the tool call was successful. Anthropic requires
            this to be `true` if the tool call is successful, and `false`
            otherwise.
    """

    content: dict[str, JSONType]
    tool_name: str
    tool_call_id: str | None
    success: bool
    role: Literal["tool"] = "tool"
    for_computer_use: bool = False
    modified_variables: list[str] | None = None

    def to_markdown(self) -> str:
        """Get the text of the tool response message.

        Returns:
            The text of the tool response message.
        """
        return (
            "## "
            + (
                "Computer use response "
                if self.for_computer_use
                else "Tool response "
            )
            + ("(Success)" if self.success else "(Failure)")
            + "\n\n"
            + "Tool call ID: "
            + (self.tool_call_id or "None")
            + "\n\n"
            + "Modified variables: "
            + (
                ", ".join(self.modified_variables)
                if self.modified_variables
                else "None"
            )
            + "\n\n"
            + "```json\n"
            + self.content_as_string
            + "\n```"
        )

    @property
    def all_text(self) -> None:
        """Get the text of the tool response message."""
        return None

    @property
    def content_as_string(self) -> str:
        """Get the content of the tool response message as a string."""
        return json.dumps(self.content)


AIMessage = (
    SystemAIMessage | UserAIMessage | AssistantAIMessage | ToolResponseAIMessage
)
"""Common interface for AI messages.

These are all the messages that can be sent to the AI. A list of these messages
should always be valid as a `messages` or `input` field for an AI provider.

Note that not all types of messages will be _returned_ by the AI, but only
[`AssistantAIMessage`][conatus.models.inputs_outputs.messages.AssistantAIMessage].
"""

ConversationAIMessage = (
    UserAIMessage | AssistantAIMessage | ToolResponseAIMessage
)
"""Common interface for conversation messages.

These are all the messages that can be part of a conversation. In other
words, everything but the [`SystemAIMessage`
][conatus.models.inputs_outputs.messages.SystemAIMessage].
"""
