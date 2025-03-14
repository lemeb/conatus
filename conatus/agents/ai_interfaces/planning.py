"""AI interface for planning a task."""

import sys
from pathlib import Path

from conatus.agents.ai_interfaces.base import (
    BaseAIInterface,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import AIResponse
from conatus.utils.run_async import run_async

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

THIS_FOLDER: Path = Path(__file__).parent
CONTEXT_MESSAGE = (
    THIS_FOLDER.parent
    / "prompts"
    / "developer_messages"
    / "general_context.txt"
).read_text()
DEVELOPER_MESSAGE = (
    THIS_FOLDER.parent
    / "prompts"
    / "developer_messages"
    / "planning_dev_message.txt"
).read_text()
PLANNING_ACTIONS_EXPLANATION = (
    THIS_FOLDER.parent / "prompts" / "task_def_actions_explanation.txt"
).read_text()


class PlanningAIInterface(BaseAIInterface):
    """AI interface for planning a task.

    The prompt asks the AI to plan the [`Task`][conatus.tasks.default.Task],
    and to give some instructions on how to execute it. These instructions can
    be used by the [`ExecutionAIInterface`
    ][conatus.agents.ai_interfaces.execution.ExecutionAIInterface] to execute
    the task.
    """

    @override
    def make_prompt(self) -> AIPrompt:
        """Make the prompt for the AI interface.

        The prompt is assembled from the following elements:

        * The task definition.
        * The variables.
        * The action docstrings.

        Returns:
            The prompt for the AI interface.
        """
        developer_prompt = CONTEXT_MESSAGE + "\n\n" + DEVELOPER_MESSAGE
        action_docstrings = self.get_docstrings_for_all_actions_xml()
        task_definition = self.get_task_definition_xml()
        variables = self.get_all_variables_xml()
        user_prompt = (
            f"{task_definition}\n\n{variables}\n\n{action_docstrings}\n\n"
        )
        return AIPrompt(
            user_prompt=user_prompt, developer_prompt=developer_prompt
        )

    @override
    def run(self) -> AIResponse:
        """Run the AI interface and return the response.

        For more information, see [`BaseAIInterface.run`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.run].

        Returns:
            The response from the AI interface.
        """
        return run_async(self.arun())

    @override
    async def arun(self) -> AIResponse:
        """Run the AI interface asynchronously.

        For more information, see [`BaseAIInterface.run`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.run].

        Returns:
            The response from the AI interface.
        """
        prompt = self.make_prompt()
        return (
            await self.model.acall_stream(prompt)
            if self.task_config.stream
            else await self.model.acall(prompt)
        )
