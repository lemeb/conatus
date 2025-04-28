"""AI interface for executing a task."""
# pyright: reportImportCycles=false

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from conatus.agents.ai_interfaces.base import (
    AIInterfaceRunFinishReason,
    BaseAIInterfaceWithRuntime,
)
from conatus.models.inputs_outputs.content_parts import (
    UserAIMessageContentPart,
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
    from conatus._types import ParamType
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


class ExecutionAIInterface(BaseAIInterfaceWithRuntime):
    """AI interface for execution.

    This is the main AI interface for executing a [`Task`
    ][conatus.tasks.default.Task]. It allows the AI to respond with either
    code snippets or tool calls, and adds some preamble to help the AI
    understand the task.

    One notable aspect of this AI interface is that you can pass `instructions`
    to the constructor. These instructions are used to help the AI understand
    the task. This is useful if you've already planned the steps of the task,
    and you want to give that information to the AI.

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

    finish_reason: AIInterfaceRunFinishReason | None

    _tool_response_buffer: list[ToolResponseAIMessage]
    """The buffer of tool responses.

    Since we generate tool responses during the `should_continue` method,
    and then return them in the `make_new_messages` method, we need to buffer
    them so that we can return them in the `make_new_messages` method.
    """

    interface_name: str = "execution_interface"

    model_type: ModelType | None = "execution"

    DEFAULT_MAX_TURNS: int = 30
    """The default maximum number of turns the AI interface can take."""

    def __init__(  # noqa: PLR0913
        self,
        *,
        runtime: Runtime,
        task_definition: TaskDefinition,
        task_config: ConsolidatedTaskConfig,
        run_writer: FileWriter | None = None,
        model_config: ModelConfig | ModelConfigTD | None = None,
        model_type: ModelType | None = None,
        computer_use_mode: bool = False,
        only_keep_one_computer_use_environment: bool = True,
        interface_name: str | None = None,
        max_turns: int | None = None,
        instructions: str | None = None,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI interface.

        Args:
            runtime: The runtime state of the agent.
            task_definition: The task definition of the agent.
            task_config: The task configuration of the agent.
            run_writer: The writer used to log run information. If `None`,
                no logging will be done.
            model_config: The configuration for the model.
            model_type: The type of model to use for the AI interface. If
                `None`, we will attempt to retrieve it from a class attribute.
            computer_use_mode: Whether to use computer use mode.
            only_keep_one_computer_use_environment: Whether to only keep one
                computer use environment.
            interface_name: The name of the AI interface. Will otherwise be
                the snake case of the class name.
            max_turns: The maximum number of turns the AI interface can take.
                Defaults to 1, but can be overridden by the subclass or the
                user in the constructor.
            instructions: The instructions for the AI interface.
            kwargs: Additional parameters for the AI interface.
        """
        super().__init__(
            runtime=runtime,
            task_definition=task_definition,
            task_config=task_config,
            run_writer=run_writer,
            model_config=model_config,
            model_type=model_type,
            computer_use_mode=computer_use_mode,
            only_keep_one_computer_use_environment=only_keep_one_computer_use_environment,
            interface_name=interface_name,
            max_turns=max_turns or self.DEFAULT_MAX_TURNS,
            **kwargs,
        )
        self.instructions = instructions
        self._tool_response_buffer = []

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
        system_message = self._make_system_message()
        variables_repr_messages = self.get_all_variables_xml(
            include_images=True,
        )
        incremental_message = self._make_incremental_message(
            variables_repr_messages=variables_repr_messages,
        )
        return AIPrompt(
            system=system_message,
            previous_messages=conversation_history,
            new_messages=[incremental_message],
            tools=self.get_tool_specifications(),
            previous_messages_id=conversation_history_id,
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
        modified_variables = self.filter_modified_variables(new_messages)
        variables_repr_messages = self.get_modified_variables_xml(
            include_images=True,
            modified_variables=[
                var
                for var in self.runtime.variables.values()
                if var.name in modified_variables
            ],
        )
        incremental_message = self._make_incremental_message(
            variables_repr_messages=variables_repr_messages,
        )
        return AIPrompt(
            system=conversation_history_system_message,
            previous_messages=conversation_history,
            new_messages=[*new_messages, incremental_message],
            tools=self.get_tool_specifications(),
            previous_messages_id=conversation_history_id,
        )

    @override
    def should_continue(self, response: AIResponse) -> bool:
        """Check if the AI interface should continue.

        Returns:
            Whether the AI interface should continue.
        """
        _, tool_responses = self.runtime.run(
            response.code_snippets,
            response.tool_calls,
        )
        self._tool_response_buffer = [*tool_responses]
        if self.runtime.is_terminated:
            self.finish_reason = "terminated"
            return False
        return super().should_continue(response=response)

    @override
    async def make_new_messages(
        self, response: AIResponse
    ) -> list[ConversationAIMessage]:
        tool_responses = self._tool_response_buffer
        self._tool_response_buffer = []
        return [*tool_responses]

    ############################################################################
    # HELPER METHODS
    ############################################################################

    def _make_system_message(self) -> SystemAIMessage:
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

    def _make_incremental_message(
        self,
        *,
        variables_repr_messages: list[UserAIMessageContentPart],
    ) -> UserAIMessage:
        steps_so_far = self.get_steps_so_far_xml()
        last_step = self.get_last_step_xml()
        steps_repr_messages = f"{steps_so_far}\n\n{last_step}\n\n"
        return UserAIMessage(
            content=[
                *variables_repr_messages,
                UserAIMessageContentTextPart(text=steps_repr_messages),
            ]
        )
