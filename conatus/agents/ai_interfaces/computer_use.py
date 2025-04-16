"""AI interface for a simple computer use loop."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from conatus.agents.ai_interfaces.base import (
    AIInterfaceRunFinishReason,
    BaseAIInterface,
)
from conatus.models.inputs_outputs.content_parts import (
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    ConversationAIMessage,
    SystemAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from conatus.models.inputs_outputs.response import AIResponse

THIS_FOLDER: Path = Path(__file__).parent
CONTEXT_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "system" / "general_context.txt"
).read_text()
SYSTEM_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "system" / "execution_dev_message.txt"
).read_text()
CU_SYSTEM_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "system" / "execution_cu_dev_message.txt"
).read_text()


class ComputerUseAIInterface(BaseAIInterface[None]):
    """AI interface for a simple computer use loop."""

    stores_history: bool = True
    interface_name: str = "computer_use"

    def make_first_prompt(self) -> list[ConversationAIMessage]:
        """Make the first prompt for the AI interface.

        Returns:
            The first prompt for the AI interface.
        """
        action_docstrings = self.get_docstrings_for_all_actions_xml(
            computer_use_mode=True
        )
        computer_use_config = (
            self.runtime.make_computer_use_config()
            if self.computer_use_mode
            else None
        )
        exclude_variables = (
            computer_use_config["variables_to_hide"]
            if computer_use_config is not None
            else None
        )
        variables = self.get_all_variables_xml(
            include_images=True, exclude_variables=exclude_variables
        )
        return [
            UserAIMessage(
                content=[
                    UserAIMessageContentTextPart(text=action_docstrings),
                    *variables,
                ]
            )
        ]

    def make_incremental_message(
        self, new_messages: list[ConversationAIMessage]
    ) -> UserAIMessage:
        """Make incremental message that displays the modified variables.

        Returns:
            The incremental message.
        """
        modified_variables_list: list[str] = []
        for message in new_messages:
            if isinstance(message, ToolResponseAIMessage):
                modified_variables_list.extend(message.modified_variables or [])
        variables_messages = self.get_modified_variables_xml(
            modified_variables=modified_variables_list,
            include_images=True,
        )
        steps_so_far = self.get_steps_so_far_xml()
        last_step = self.get_last_step_xml()
        steps_repr_messages = f"{steps_so_far}\n\n{last_step}\n\n"
        return UserAIMessage(
            content=[
                *variables_messages,
                UserAIMessageContentTextPart(text=steps_repr_messages),
            ]
        )

    def get_system_message(self) -> SystemAIMessage:
        """Get the system message.

        Returns:
            The system message.
        """
        return SystemAIMessage(
            content=(
                CONTEXT_MESSAGE
                + "\n\n"
                + CU_SYSTEM_MESSAGE
                + "\n\n"
                + self.get_task_definition_xml()
            )
        )

    @override
    def make_prompt(
        self,
        *,
        previous_response: AIResponse | None = None,
        new_messages: list[ConversationAIMessage] | None = None,
        previous_messages_id: str | None = None,
    ) -> AIPrompt:
        """Make the prompt for the AI interface.

        Args:
            previous_response: The previous response. If `None`, the AI
                interface should make a new prompt from scratch.
            new_messages: The new messages to include in the prompt. If
                `previous_messages_id` is not provided, the AI interface should
                append the new messages to the previous prompt.
            previous_messages_id: The ID of the last response. If provided, the
                AI interface should not use the history of the messages, but
                only focus on the new messages.

        Returns:
            The prompt that will be sent to the [`BaseAIModel`
                ][conatus.models.ai_models.base.BaseAIModel].
        """
        system_message = self.get_system_message()
        if (
            (previous_response is None)
            and (new_messages is None)
            and (previous_messages_id is None)
        ):
            return AIPrompt(
                system=system_message,
                messages=self.make_first_prompt(),
                tools=self.get_tool_specifications(),
                computer_use_config=self.runtime.make_computer_use_config(),
                previous_messages_id=previous_messages_id,
            )
        history = (
            previous_response.conversation_history
            if previous_response is not None
            else []
        )
        new_messages = new_messages or []
        new_messages.append(self.make_incremental_message(new_messages))

        return AIPrompt(
            system=self.get_system_message(),
            previous_messages=history,
            new_messages=new_messages,
            tools=self.get_tool_specifications(),
            computer_use_config=self.runtime.make_computer_use_config(),
            previous_messages_id=previous_messages_id,
        )

    @override
    def extract_result(
        self,
        *,
        latest_response: AIResponse,
        latest_prompt: AIPrompt,
        cost: float,
        finish_reason: AIInterfaceRunFinishReason,
    ) -> None:
        """Extract the result from the latest response.

        Args:
            latest_response: The latest response.
            latest_prompt: The latest prompt.
            cost: The cost of the latest response.
            finish_reason: The reason the latest response finished.
        """
