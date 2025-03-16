"""AI interface for executing a task."""

import sys
from pathlib import Path
from typing import cast

from conatus._types import SimpleDict
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from conatus.agents.ai_interfaces.base import BaseAIInterface
from conatus.models.config import ModelConfig
from conatus.models.inputs_outputs.content_parts import (
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    DeveloperAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, AIToolSpecification
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.inputs_outputs.tool_calls import ComputerUseConfig
from conatus.runtime.runtime import Runtime
from conatus.runtime.variable import RuntimeVariable
from conatus.tasks.config import ConsolidatedTaskConfig
from conatus.tasks.definition import TaskDefinition
from conatus.utils.browser.simple import SimpleBrowser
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
    / "execution_dev_message.txt"
).read_text()
CU_DEVELOPER_MESSAGE = (
    THIS_FOLDER.parent
    / "prompts"
    / "developer_messages"
    / "execution_cu_dev_message.txt"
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

    computer_use_mode: bool
    """Whether the AI interface uses computer use actions.

    If this is `True`, the interface will do the following:

    * It will only show the tool calls that are compatible with the computer-use
      action.
    * It will use the `computer-use-preview` model.
    """

    only_keep_one_computer_use_environment: bool
    """Whether to only keep one computer use environment.

    If this is `True`, the interface will only keep one computer use
    environment at a time. This means that, if for example, multiple browsers
    are open, the interface will only use the one that was created last.
    """

    def __init__(
        self,
        *,
        runtime: Runtime,
        task_definition: TaskDefinition,
        task_config: ConsolidatedTaskConfig,
        model_config: ModelConfig | SimpleDict | None = None,
        instructions: str | None = None,
        computer_use_mode: bool = False,
        only_keep_one_computer_use_environment: bool = True,
    ) -> None:
        """Initialize the AI interface.

        Args:
            model_config: The configuration for the model.
            runtime: The runtime of the agent.
            task_definition: The task definition of the agent.
            task_config: The task configuration of the agent.
            instructions: The instructions for the AI interface.
            computer_use_mode: Whether to use computer use mode.
            only_keep_one_computer_use_environment: Whether to only keep one
                computer use environment.
        """
        super().__init__(
            runtime=runtime,
            task_definition=task_definition,
            task_config=task_config,
            model_config=model_config,
        )
        self.instructions = instructions
        self.computer_use_mode = computer_use_mode
        self.only_keep_one_computer_use_environment = (
            only_keep_one_computer_use_environment
        )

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
                    a.function_info,
                    compatible_variables=formatted_compatibility_matrix.get(
                        a.name, {}
                    ),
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

    def filter_computer_use_environment_vars(
        self,
    ) -> tuple[RuntimeVariable | None, list[RuntimeVariable]]:
        """Filter the computer use environments.

        Returns:
            (RuntimeVariable | None): The variable to use for the computer
                use environment.
            (list[RuntimeVariable]): The variables that need to be hidden to
                the AI.
        """
        # TODO(lemeb): Implement a standard interface for CU environments;
        # right now we're only checking for SimpleBrowser.
        # CTUS-71
        var_to_use: RuntimeVariable | None = None
        vars_to_hide: list[RuntimeVariable] = []
        for var in reversed(list(self.runtime.variables.values())):
            if isinstance(var.value, SimpleBrowser):
                if var_to_use is not None:
                    vars_to_hide.append(var)
                else:
                    var_to_use = var
        return var_to_use, vars_to_hide

    def make_computer_use_config(self) -> ComputerUseConfig | None:
        """Make the computer use config for the AI interface.

        Returns:
            The computer use config for the AI interface.

        Raises:
            ValueError: If the browser display width and height are not set.
        """
        if not self.computer_use_mode:
            return None
        var_to_use, vars_to_hide = self.filter_computer_use_environment_vars()
        if var_to_use is None:
            return None
        browser = cast("SimpleBrowser", var_to_use.value)
        display_width = browser.display_width
        display_height = browser.display_height
        if display_width is None or display_height is None:
            msg = (
                "The browser display width and height are not set. "
                "This is likely a bug in the browser."
            )
            raise ValueError(msg)
        return ComputerUseConfig(
            environment="browser",
            display_width=display_width,
            display_height=display_height,
            environment_variable=var_to_use,
            variables_to_hide=vars_to_hide,
        )

    @override
    def make_prompt(self) -> AIPrompt:
        """Make the prompt for the AI interface.

        The prompt is assembled from the following elements:

        * The task definition.
        * The instructions.
        * The variables, with their image representations if they have one.
        * The action docstrings.
        * The steps so far.
        * The latest step taken.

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
        computer_use_config = self.make_computer_use_config()
        exclude_variables = (
            computer_use_config["variables_to_hide"]
            if computer_use_config is not None
            else None
        )
        variables = self.get_all_variables_xml(
            as_content_parts=True,
            exclude_variables=exclude_variables,
        )
        user_prompt_part1 = (
            f"{action_docstrings}\n\n{steps_so_far}\n\n{last_step}\n\n"
        )
        return AIPrompt(
            messages=[
                DeveloperAIMessage(content=developer_prompt),
                UserAIMessage(
                    content=[
                        UserAIMessageContentTextPart(text=user_prompt_part0),
                        *variables,
                        UserAIMessageContentTextPart(text=user_prompt_part1),
                    ]
                ),
            ],
            tools=self.get_tool_specifications(),
            computer_use_config=computer_use_config,
        )

    @override
    def run(self) -> AIResponse:
        """Run the AI interface.

        The method is tasked to assemble the prompt, call the model, and
        return an AI response that can be processed by the agent.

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
