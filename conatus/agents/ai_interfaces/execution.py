"""AI interface for executing a task."""

import sys
from pathlib import Path

from conatus._types import SimpleDict
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from conatus.agents.ai_interfaces.base import BaseAIInterface
from conatus.models.config import ModelConfig
from conatus.models.messages import AIPrompt, AIResponse, AIToolSpecification
from conatus.runtime.runtime import Runtime
from conatus.tasks.config import ConsolidatedTaskConfig
from conatus.tasks.definition import TaskDefinition

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


THIS_FOLDER: Path = Path(__file__).parent
DEVELOPER_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "execution_dev_message.txt"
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
        model_config: ModelConfig | SimpleDict | None = None,
        instructions: str | None = None,
    ) -> None:
        """Initialize the AI interface.

        Args:
            model_config: The configuration for the model.
            runtime: The runtime of the agent.
            task_definition: The task definition of the agent.
            task_config: The task configuration of the agent.
            instructions: The instructions for the AI interface.
        """
        super().__init__(
            runtime=runtime,
            task_definition=task_definition,
            task_config=task_config,
            model_config=model_config,
        )
        self.instructions = instructions

    def get_tool_specifications(self) -> list[AIToolSpecification]:
        """Get the tool specifications for the agent.

        The tool specifications are extracted from the available actions in
        the runtime.

        Returns:
            A list of tool specifications.
        """
        tool_specifications: list[AIToolSpecification] = []
        available_actions = self.runtime.available_actions
        formatted_compatibility_matrix = (
            self.runtime.format_compatibility_matrix_for_json_schema()
        )
        for a in available_actions:
            a._pydantic_models.json_schema = (  # pyright: ignore[reportPrivateUsage] # noqa: SLF001
                generate_pydantic_json_schema_model(
                    a._function_info,  # pyright: ignore[reportPrivateUsage] # noqa: SLF001
                    compatible_variables=formatted_compatibility_matrix[a.name],
                    all_variables=list(self.runtime.variables.keys()),
                )
            )
            tool_specifications.append(
                AIToolSpecification(
                    name=a.name,
                    json_schema_pydantic_model=a.json_schema_pydantic_model,
                )
            )
        return tool_specifications

    @override
    def make_prompt(self) -> AIPrompt:
        """Make the prompt for the AI interface.

        The prompt is assembled from the following elements:

        * The task definition.
        * The instructions.
        * The variables.
        * The action docstrings.
        * The steps so far.
        * The latest step taken.

        Returns:
            The prompt for the AI interface.
        """
        developer_prompt = DEVELOPER_MESSAGE
        action_docstrings = self.get_docstrings_for_all_actions_xml()
        task_definition = self.get_task_definition_xml()
        variables = self.get_all_variables_xml()
        steps_so_far = self.get_steps_so_far_xml()
        last_step = self.get_last_step_xml()
        instructions_str = (
            self.custom_xml(self.instructions, tag="instructions")
            if self.instructions
            else ""
        )
        user_prompt = (
            f"{task_definition}\n\n"
            f"{instructions_str}\n\n"
            f"{variables}\n\n"
            f"{action_docstrings}\n\n"
            f"{steps_so_far}\n\n"
            f"{last_step}\n\n"
        )
        return AIPrompt(
            user_prompt=user_prompt,
            developer_prompt=developer_prompt,
            tools=self.get_tool_specifications(),
        )

    @override
    def process_ai_response(self, raw_response: AIResponse) -> AIResponse:
        """Process the AI response.

        Args:
            raw_response: The raw response from the AI interface.

        Returns:
            The processed response from the AI interface.
        """
        return raw_response

    @override
    def run(self) -> AIResponse:
        """Run the AI interface.

        The method is tasked to assemble the prompt, call the model, and
        return an AI response that can be processed by the agent.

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
