"""AI interface for planning a task."""

import sys
from pathlib import Path

from conatus.agents.ai_interfaces.base import BaseAIInterface
from conatus.models.messages import AIPrompt, AIResponse

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

THIS_FOLDER: Path = Path(__file__).parent
DEVELOPER_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "planning_dev_message.txt"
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
        developer_prompt = DEVELOPER_MESSAGE
        action_docstrings = self.get_docstrings_for_all_actions_xml()
        task_definition = self.get_task_definition_xml()
        variables = self.get_all_variables_xml()
        user_prompt = (
            f"{task_definition}\n\n"
            f"{variables}\n\n"
            f"{action_docstrings}\n\n"
        )
        return AIPrompt(
            user_prompt=user_prompt, developer_prompt=developer_prompt
        )

    @override
    def process_ai_response(self, raw_response: AIResponse) -> AIResponse:
        """Process the AI response.

        Args:
            raw_response: The raw response from the AI interface.

        Returns:
            The processed AI response.
        """
        return raw_response

    @override
    def run(self) -> AIResponse:
        """Run the AI interface and return the response.

        For more information, see [`BaseAIInterface.run`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.run].

        Returns:
            The response from the AI interface.
        """
        # The following is an example implementation, but will not work
        # because the `run` method is abstract.
        prompt = self.make_prompt()
        raw_response = (
            self.model.call_stream(prompt)
            if self.task_config.stream
            else self.model.call(prompt)
        )
        return self.process_ai_response(raw_response)

    @override
    async def arun(self) -> AIResponse:
        """Run the AI interface asynchronously.

        For more information, see [`BaseAIInterface.run`
        ][conatus.agents.ai_interfaces.base.BaseAIInterface.run].

        Returns:
            The response from the AI interface.
        """
        # The following is an example implementation, but will not work
        # because the `arun` method is abstract.
        prompt = self.make_prompt()
        raw_response = (
            await self.model.acall_stream(prompt)
            if self.task_config.stream
            else await self.model.acall(prompt)
        )
        return self.process_ai_response(raw_response)
