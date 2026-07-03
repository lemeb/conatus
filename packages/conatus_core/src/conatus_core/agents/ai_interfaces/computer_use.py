"""AI interface for a simple computer use loop."""
# pyright: reportImportCycles=false

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, cast

from conatus_llm.inputs_outputs.content_parts import (
    UserAIMessageContentTextPart,
)
from conatus_llm.inputs_outputs.messages import (
    ConversationAIMessage,
    SystemAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
)
from conatus_llm.inputs_outputs.prompt import AIPrompt

from conatus_core.agents.ai_interfaces.execution import ExecutionAIInterface

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from conatus_llm.inputs_outputs.response import AIResponse
    from conatus_llm.names import ModelType

    from conatus_core.agents.ai_interfaces.base import (
        AIInterfaceRunFinishReason,
    )
    from conatus_core.runtime.variable import RuntimeVariable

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


class ComputerUseAIInterface(ExecutionAIInterface):
    """AI interface using native computer use abilities."""

    interface_name: str = "computer_use"
    model_type: ModelType | None = "computer_use"
    _tool_response_buffer: list[ToolResponseAIMessage]
    finish_reason: AIInterfaceRunFinishReason | None
    computer_use_mode: bool = True
    only_keep_one_computer_use_environment: bool = True
    max_turns: int = 30

    # NOTE: Streaming does not work well with the computer use mode.
    stream: bool = False

    ############################################################################
    # OVERRIDES
    ############################################################################

    @override
    def make_first_prompt(
        self,
        *,
        conversation_history: list[ConversationAIMessage],
        conversation_history_id: str | None,
        conversation_history_system_message: SystemAIMessage | None,
    ) -> AIPrompt:
        action_docstrings = self.get_docstrings_for_all_actions_xml(
            computer_use_mode=True
        )
        computer_use_config = self.runtime.make_computer_use_config()
        if computer_use_config is None:
            msg = "No computer use environment found."
            raise ValueError(msg)

        # The config stores the structural `RuntimeVariable` Protocol, but
        # these values originate from `self.runtime.variables` and are the
        # concrete runtime variables, so the narrowing cast is sound.
        exclude_variables = cast(
            "list[RuntimeVariable]",
            list(computer_use_config["variables_to_hide"]),
        )
        variables = self.get_all_variables_xml(
            include_images=True, exclude_variables=exclude_variables
        )
        messages = [
            UserAIMessage(
                content=[
                    UserAIMessageContentTextPart(text=action_docstrings),
                    *variables,
                ]
            )
        ]
        return AIPrompt(
            system=self._get_system_message(),
            previous_messages=conversation_history,
            new_messages=messages,
            tools=self.get_tool_specifications(computer_use_mode=True),
            computer_use_config=computer_use_config,
            # NOTE: OpenAI does not support the previous_messages_id parameter
            # for the computer use mode.
            previous_messages_id=None,
        )

    @override
    def make_new_prompt(
        self,
        *,
        conversation_history: list[ConversationAIMessage],
        conversation_history_id: str | None,
        conversation_history_system_message: SystemAIMessage | None,
        previous_response: AIResponse | None,
        new_messages: list[ConversationAIMessage],
    ) -> AIPrompt:
        incremental_message = self._make_incremental_message_cu(new_messages)
        return AIPrompt(
            system=self._get_system_message(),
            previous_messages=conversation_history,
            new_messages=[incremental_message],
            tools=self.get_tool_specifications(computer_use_mode=True),
            computer_use_config=self.runtime.make_computer_use_config(),
            # NOTE: OpenAI does not support the previous_messages_id parameter
            # for the computer use mode.
            previous_messages_id=None,
        )

    ############################################################################
    # HELPER METHODS
    ############################################################################

    def _make_incremental_message_cu(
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

    def _get_system_message(self) -> SystemAIMessage:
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
