"""Simple, React-style AI interface."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from conatus_llm.inputs_outputs.messages import (
    ConversationAIMessage,
    SystemAIMessage,
)
from conatus_llm.inputs_outputs.prompt import AIPrompt

from conatus_core.agents.ai_interfaces.execution import ExecutionAIInterface

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        override,
    )

if TYPE_CHECKING:
    from conatus_common._types import ParamType
    from conatus_common.io.file import FileWriter
    from conatus_llm.config import ModelConfig, ModelConfigTD
    from conatus_llm.inputs_outputs.response import AIResponse
    from conatus_llm.names import ModelType

    from conatus_core.runtime.runtime import Runtime
    from conatus_core.tasks.config import ConsolidatedTaskConfig
    from conatus_core.tasks.definition import TaskDefinition

THIS_FOLDER: Path = Path(__file__).parent
CONTEXT_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "system" / "react_dev_message.txt"
).read_text()


class ReactAIInterface(ExecutionAIInterface):
    """Simple, ReAct-style AI interface.

    It requires a [`Runtime`][conatus_core.runtime.Runtime] object, a
    [`TaskDefinition`][conatus_core.tasks.definition.TaskDefinition] and a
    [`TaskConfig`][conatus_core.tasks.config.TaskConfig] object to be passed to
    the
    constructor.

    One notable aspect of this AI interface is that it forces the
    [`Runtime`][conatus_core.runtime.Runtime] object to hide variables from the
    AI.
    This means that (1) only actions with JSON-serializable arguments are
    supported, and (2) the AI will not be able to see the variables that are
    not part of the task.
    """

    interface_name: str = "react_interface"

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
        stop_if_no_tool_calls: bool = False,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI interface.

        Args:
            runtime: The runtime state of the agent.
            task_definition: The task definition of the agent.
            task_config: The task configuration of the agent.
            run_writer: The writer used to log run information.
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
            stop_if_no_tool_calls: Whether to stop the run if no tool calls are
                made. Defaults to `False`.
            kwargs: Additional parameters for the AI interface.
        """
        runtime.hide_from_ai = True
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
            max_turns=max_turns,
            instructions=instructions,
            stop_if_no_tool_calls=stop_if_no_tool_calls,
            **kwargs,
        )

    def make_system_message(self) -> SystemAIMessage:
        """Make the system message for the AI interface.

        Returns:
            The system message for the AI interface.
        """
        task_definition = self.get_task_definition_xml()
        starting_variables = self.get_starting_variables_xml(
            include_images=False
        )

        return SystemAIMessage(
            content=(
                CONTEXT_MESSAGE
                + "\n\n"
                + "Here's the general task for you to accomplish:\n\n"
                + task_definition
                + "\n\n"
                + "Here are the particular inputs to the task today:\n\n"
                + starting_variables
                + "\n\n"
            )
        )

    @override
    def make_first_prompt(
        self,
        *,
        conversation_history: list[ConversationAIMessage],
        conversation_history_id: str | None,
        conversation_history_system_message: SystemAIMessage | None,
    ) -> AIPrompt:
        """Make the first prompt for the AI interface.

        This method is used to make the first prompt for the AI interface.
        It is called by the [`BaseAIInterface.run`
        ][conatus_core.agents.ai_interfaces.base.BaseAIInterface.run] method.

        Args:
            conversation_history: The conversation history.
            conversation_history_id: The ID of the conversation history.
            conversation_history_system_message: The system message of the
                conversation history.

        Returns:
            The first prompt for the AI interface.
        """
        system_message = self.make_system_message()
        return AIPrompt(
            system=system_message,
            previous_messages=conversation_history,
            new_messages=[],
            previous_messages_id=conversation_history_id,
            tools=self.get_tool_specifications(
                computer_use_mode=self.computer_use_mode
            ),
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
        """Make a new prompt for the AI interface.

        This method is used to make a new prompt for the AI interface.
        It is called by the [`BaseAIInterface.run`
        ][conatus_core.agents.ai_interfaces.base.BaseAIInterface.run] method.

        Args:
            conversation_history: The conversation history.
            conversation_history_id: The ID of the conversation history.
            conversation_history_system_message: The system message of the
                conversation history.
            previous_response: The previous response received from the AI.
                Normally, if you just care about the conversation history, you
                can ignore this. It's useful to retrieve things like structured
                outputs, cost, etc.
            new_messages: The new messages to send to the AI. Similarly, they
                should be naturally be added to the conversation history, but
                if there is specific processing you need to do, that variable
                allows you to distinguish them specifically.

        Returns:
            The new prompt for the AI interface.
        """
        return AIPrompt(
            system=conversation_history_system_message,
            previous_messages=conversation_history,
            new_messages=new_messages,
            previous_messages_id=conversation_history_id,
            tools=self.get_tool_specifications(
                computer_use_mode=self.computer_use_mode
            ),
        )
