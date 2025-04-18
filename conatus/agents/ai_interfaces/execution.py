"""AI interface for executing a task."""
# pyright: reportImportCycles=false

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
    AIMessage,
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
    from conatus.io.file import FileWriter
    from conatus.models.config import ModelConfig, ModelConfigTD
    from conatus.models.inputs_outputs.response import AIResponse
    from conatus.models.names import ModelType
    from conatus.runtime.runtime import Runtime
    from conatus.tasks.config import ConsolidatedTaskConfig
    from conatus.tasks.definition import TaskDefinition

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


class ExecutionAIInterface(BaseAIInterface[None]):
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

    interface_name: str = "execution_interface"

    model_type: ModelType | None = "execution"

    def __init__(  # noqa: PLR0913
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
        history: list[AIMessage] | None = None,
        stores_history: bool | None = None,
        interface_run_count: int = 0,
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
            history: The history of the conversation.
            stores_history: Whether to store the history of the conversation.
            interface_run_count: The run count of the AI interface.
        """
        super().__init__(
            runtime=runtime,
            task_definition=task_definition,
            task_config=task_config,
            model_config=model_config,
            history=history,
            computer_use_mode=computer_use_mode,
            tool_responses=tool_responses,
            only_keep_one_computer_use_environment=only_keep_one_computer_use_environment,
            run_writer=run_writer,
            stores_history=stores_history,
            interface_run_count=interface_run_count,
        )
        self.instructions = instructions

    def make_system_message(self) -> SystemAIMessage:
        """Make the system message.

        Returns:
            The system message.
        """
        task_definition = self.get_task_definition_xml()
        instructions_str = (
            self.custom_xml(self.instructions, tag="instructions")
            if self.instructions
            else ""
        )
        system_message = (
            CONTEXT_MESSAGE
            + "\n\n"
            + SYSTEM_MESSAGE
            + "\n\n"
            + task_definition
            + "\n\n"
            + instructions_str
        )
        return SystemAIMessage(content=system_message)

    @override
    def make_prompt(
        self,
        *,
        previous_response: AIResponse | None = None,
        new_messages: list[ConversationAIMessage] | None = None,
        previous_messages_id: str | None = None,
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
            previous_response: The previous response. If `None`, the AI
                interface should make a new prompt from scratch.
            new_messages: The new messages to append to the prompt. If
                `previous_messages_id` is not provided, the AI interface should
                append the new messages to the previous prompt.
            previous_messages_id: The ID of the last response. If provided, the
                AI interface should not use the history of the messages, but
                only focus on the new messages.

        Returns:
            The prompt for the AI interface.
        """
        system_message = self.make_system_message()
        if new_messages is not None:
            modified_variables = self.filter_modified_variables(new_messages)
            variables_repr_messages = self.get_modified_variables_xml(
                include_images=True,
                modified_variables=[
                    var
                    for var in self.runtime.variables.values()
                    if var.name in modified_variables
                ],
            )
        else:
            variables_repr_messages = self.get_all_variables_xml(
                include_images=True,
            )
        steps_so_far = self.get_steps_so_far_xml()
        last_step = self.get_last_step_xml()
        steps_repr_messages = f"{steps_so_far}\n\n{last_step}\n\n"
        new_messages = new_messages or []
        incremental_message = UserAIMessage(
            content=[
                *variables_repr_messages,
                UserAIMessageContentTextPart(text=steps_repr_messages),
            ]
        )
        return AIPrompt(
            system=system_message,
            previous_messages=previous_response.conversation_history
            if previous_response is not None
            else [],
            new_messages=[*new_messages, incremental_message],
            tools=self.get_tool_specifications(),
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
