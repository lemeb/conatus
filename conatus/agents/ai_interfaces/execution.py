"""AI interface for executing a task."""
# pyright: reportImportCycles=false

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from conatus.agents.ai_interfaces.base import BaseAIInterface
from conatus.models.inputs_outputs.content_parts import (
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AIMessage,
    DeveloperAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from conatus.io.file import FileWriter
    from conatus.models.config import ModelConfig, ModelConfigTD
    from conatus.runtime.runtime import Runtime
    from conatus.tasks.config import ConsolidatedTaskConfig
    from conatus.tasks.definition import TaskDefinition


THIS_FOLDER: Path = Path(__file__).parent
CONTEXT_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "system" / "general_context.txt"
).read_text()
DEVELOPER_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "system" / "execution_dev_message.txt"
).read_text()
CU_DEVELOPER_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "system" / "execution_cu_dev_message.txt"
).read_text()


class ExecutionAIInterface(BaseAIInterface):
    """AI interface for execution.

    This is the main AI interface for executing a [`Task`
    ][conatus.tasks.default.Task]. It allows the AI to respond with either
    code snippets or tool calls, and adds some preamble to help the AI
    understand the task.

    For more information, look at the `agents/prompts/execution_dev_message.txt`
    file, which contains the developer message that is added to the prompt.
    """

    instructions: str | None
    """The instructions for the AI interface.

    These instructions are optional, and are used to help the AI understand
    the [`Task`][conatus.tasks.default.Task]. The [`PlanningAIInterface`
    ][conatus.agents.ai_interfaces.planning.PlanningAIInterface] was designed
    with this in mind.
    """

    def __init__(
        self,
        *,
        runtime: Runtime,
        task_definition: TaskDefinition,
        task_config: ConsolidatedTaskConfig,
        run_writer: FileWriter,
        model_config: ModelConfig | ModelConfigTD | None = None,
        instructions: str | None = None,
        computer_use_mode: bool = False,
        only_keep_one_computer_use_environment: bool = True,
        tool_responses: list[ToolResponseAIMessage] | None = None,
        previous_messages: list[AIMessage] | None = None,
    ) -> None:
        """Initialize the AI interface.

        Args:
            runtime: The runtime of the agent.
            task_definition: The task definition of the agent.
            task_config: The task configuration of the agent.
            run_writer: The writer used to log run information.
            model_config: The configuration for the model.
            instructions: The instructions for the AI interface.
            computer_use_mode: Whether to use computer use mode.
            only_keep_one_computer_use_environment: Whether to only keep one
                computer use environment.
            tool_responses: The tool responses to append to the prompt.
            previous_messages: The previous messages to prepend to the prompt.
        """
        super().__init__(
            runtime=runtime,
            task_definition=task_definition,
            task_config=task_config,
            model_config=model_config,
            previous_messages=previous_messages,
            computer_use_mode=computer_use_mode,
            tool_responses=tool_responses,
            only_keep_one_computer_use_environment=only_keep_one_computer_use_environment,
            run_writer=run_writer,
        )
        self.instructions = instructions

    @override
    def make_prompt(
        self,
        *,
        with_history: bool = False,
        new_messages: list[AIMessage] | None = None,
        previous_response_id: str | None = None,
    ) -> AIPrompt:
        """Make the prompt for the AI interface.

        The prompt is assembled from the following elements:

        * The task definition.
        * The instructions.
        * The variables, with their image representations if they have one.
        * The action docstrings.
        * The steps so far.
        * The latest step taken.

        Args:
            with_history: Whether to use the history of the conversation.
            new_messages: The new messages to append to the prompt.
            previous_response_id: The ID of the last response.

        Returns:
            The prompt for the AI interface.
        """
        developer_prompt = CONTEXT_MESSAGE + "\n\n" + DEVELOPER_MESSAGE
        action_docstrings = self.get_docstrings_for_all_actions_xml()
        task_definition = self.get_task_definition_xml()
        steps_so_far = self.get_steps_so_far_xml()
        last_step = self.get_last_step_xml()
        instructions_str = (
            self.custom_xml(self.instructions, tag="instructions")
            if self.instructions
            else ""
        )
        user_prompt_part0 = f"{task_definition}\n\n{instructions_str}\n\n"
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
            include_images=True,
            exclude_variables=exclude_variables,
        )
        user_prompt_part1 = (
            f"{action_docstrings}\n\n{steps_so_far}\n\n{last_step}\n\n"
        )
        previous_messages = (
            [
                UserAIMessage(
                    "For your reference, here are"
                    " your previous reasoning traces and actions"
                ),
                *self.history,
            ]
            if self.history
            else []
        )
        tool_responses = self.tool_responses or []
        return AIPrompt(
            messages=[
                DeveloperAIMessage(content=developer_prompt),
                *previous_messages,
                UserAIMessage(
                    content=[
                        UserAIMessageContentTextPart(text=user_prompt_part0),
                        *variables,
                        UserAIMessageContentTextPart(text=user_prompt_part1),
                    ]
                ),
                *tool_responses,
            ],
            tools=self.get_tool_specifications(),
            computer_use_config=computer_use_config,
        )
