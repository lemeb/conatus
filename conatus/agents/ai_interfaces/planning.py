"""AI interface for planning a task."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from conatus.agents.ai_interfaces.base import (
    AIInterfaceRunFinishReason,
    BaseAIInterface,
)
from conatus.models.inputs_outputs.prompt import AIPrompt

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from conatus.models.inputs_outputs.messages import ConversationAIMessage
    from conatus.models.inputs_outputs.response import AIResponse
    from conatus.models.names import ModelType

THIS_FOLDER: Path = Path(__file__).parent
CONTEXT_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "system" / "general_context.txt"
).read_text()
SYSTEM_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "system" / "planning_dev_message.txt"
).read_text()
PLANNING_ACTIONS_EXPLANATION = (
    THIS_FOLDER.parent / "prompts" / "task_def_actions_explanation.txt"
).read_text()


class PlanningAIInterface(BaseAIInterface[str]):
    """AI interface for planning a task.

    The prompt asks the AI to plan the [`Task`][conatus.tasks.default.Task],
    and to give some instructions on how to execute it. These instructions can
    be used by the [`ExecutionAIInterface`
    ][conatus.agents.ai_interfaces.execution.ExecutionAIInterface] to execute
    the task.
    """

    interface_name: str = "planning_interface"

    model_type: ModelType | None = "reasoning"

    @override
    def make_prompt(
        self,
        *,
        previous_response: AIResponse | None = None,
        new_messages: list[ConversationAIMessage] | None = None,
        previous_messages_id: str | None = None,
    ) -> AIPrompt[str]:
        """Make the prompt for the AI interface.

        The prompt is assembled from the following elements:

        * The task definition.
        * The variables.
        * The action docstrings.

        Args:
            previous_response: The previous response. If `None`, the AI
                interface should make a new prompt from scratch.
            new_messages: The new messages to include in the prompt. If
                `previous_messages_id` is not provided, the AI interface should
                append the new messages to the previous prompt.
            previous_messages_id: The ID of the previous response. If provided,
                the AI interface should not use the history of the messages, but
                only focus on the new messages.

        Returns:
            The prompt for the AI interface.
        """
        system_message = CONTEXT_MESSAGE + "\n\n" + SYSTEM_MESSAGE
        action_docstrings = self.get_docstrings_for_all_actions_xml()
        task_definition = self.get_task_definition_xml()
        variables = self.get_all_variables_xml()
        user_prompt = (
            f"{task_definition}\n\n{variables}\n\n{action_docstrings}\n\n"
        )
        return AIPrompt(
            user=user_prompt,
            system=system_message,
        )

    @override
    def extract_result(
        self,
        *,
        latest_response: AIResponse,
        latest_prompt: AIPrompt,
        cost: float,
        finish_reason: AIInterfaceRunFinishReason,
    ) -> str:
        """Extract the result of the AI interface.

        This is not an abstract method, because we want to leave the option
        to not implement this method in subclasses.

        Returns:
            The instructions as retrieved by the AI interface.

        Raises:
            RuntimeError: If the response is `None`.
        """
        if self.latest_response is None:
            msg = "No response to process"
            raise RuntimeError(msg)
        return self.latest_response.all_text or ""
