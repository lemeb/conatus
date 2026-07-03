"""AI interface for planning a task."""
# This module's `__init__` annotates `task_definition: TaskDefinition`, which
# (under TYPE_CHECKING) forms an import cycle planning -> tasks.definition ->
# agents.base -> planning. The cycle is type-checking-only and harmless at
# runtime, so we silence reportImportCycles for this file.
# pyright: reportImportCycles=false

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from conatus_llm.inputs_outputs.prompt import AIPrompt

from conatus_core.agents.ai_interfaces.base import (
    BaseAIInterfaceWithTask,
)

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections.abc import Collection

    from conatus_common._types import ParamType
    from conatus_common.io.file import FileWriter
    from conatus_llm.config import ModelConfig, ModelConfigTD
    from conatus_llm.inputs_outputs.messages import (
        ConversationAIMessage,
        SystemAIMessage,
    )
    from conatus_llm.inputs_outputs.response import AIResponse
    from conatus_llm.names import ModelType

    from conatus_core.runtime.runtime import Runtime
    from conatus_core.tasks.config import ConsolidatedTaskConfig
    from conatus_core.tasks.definition import TaskDefinition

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


class PlanningAIInterface(BaseAIInterfaceWithTask):
    """AI interface for planning a task.

    The prompt asks the AI to plan the [`Task`][conatus_core.tasks.default.Task],
    and to give some instructions on how to execute it. These instructions can
    be used by the [`ExecutionAIInterface`
    ][conatus_core.agents.ai_interfaces.execution.ExecutionAIInterface] to execute
    the task.

    A few notes:

    1. We will use, when possible, reasoning models to plan the task. For more
       information on which model is selected for each provider, see the
       [`default_model_name`
       ][conatus_llm.base.BaseAIModel.default_model_name] implementation
       for [OpenAI
       ][conatus_llm.open_ai.open_ai.OpenAIModel.default_model_name],
       [Anthropic
       ][conatus_llm.anthropic.anthropic.AnthropicAIModel.default_model_name],
       and [Google
       ][conatus_llm.google.google.GoogleAIModel.default_model_name].

    2. The prompt is assembled from the following elements:

       * The task definition.
       * The variables (which, for now, do not include images).
       * The action docstrings (since they will not be given as tool schemas).

    3. We do not expect any structured output from the AI, so the payload
       returned by the [`run`
       ][conatus_core.agents.ai_interfaces.base.BaseAIInterface.run] method will
       have a string result.

    ```python
    from conatus_actions.starter_packs import browsing_actions
    from conatus_common.io.file import FileWriter
    from conatus_core.tasks.decorator import task
    from conatus_core.agents.ai_interfaces.planning import PlanningAIInterface
    from conatus_core.tasks.callable_parsing.runtime import generate_state_and_runtime

    @task(actions=[browsing_actions])
    def get_hn_headlines_for_day(year: int, month: int, day: int) -> list[str]:
        \"\"\"Get the Hacker News headlines for a given day.\"\"\"
        pass

    # Let's just create a runtime for this example
    state, runtime = generate_state_and_runtime(
        task=get_hn_headlines_for_day,
        args=[2024, 10, 4],
    )

    # Let's create the AI interface
    ai_interface = PlanningAIInterface(
        runtime=runtime,
        task_definition=get_hn_headlines_for_day.definition,
        task_config=get_hn_headlines_for_day.config,
        run_writer=FileWriter(),
    )

    # Let's run the AI interface
    payload = ai_interface.run()
    print(payload.result)
    # > "1. PLAN A -- a. I would first start a browser..."
    ```

    """  # noqa: E501

    interface_name: str = "planning_interface"

    model_type: ModelType | None = "reasoning"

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
        stop_if_no_tool_calls: bool = True,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the planning interface.

        Planning is **one-shot**: it emits a single plan (text, with no tool
        calls), so the run must stop as soon as a turn makes no tool call.
        Hence `stop_if_no_tool_calls` defaults to `True` here -- unlike the
        execution-oriented base default (`False`), which is correct for the
        execution loop (a reasoning turn may legitimately make no tool call
        mid-run) but would otherwise loop planning all the way to `max_turns`,
        re-emitting the same plan dozens of times.

        Args:
            runtime: The runtime state of the agent.
            task_definition: The task definition of the agent.
            task_config: The task configuration of the agent.
            run_writer: The writer used to log run information.
            model_config: The configuration for the model.
            model_type: The type of model to use. If `None`, taken from the
                class attribute (`"reasoning"` for planning).
            computer_use_mode: Whether to use computer use mode.
            only_keep_one_computer_use_environment: Whether to only keep one
                computer use environment.
            interface_name: The name of the AI interface.
            max_turns: The maximum number of turns. With one-shot planning this
                is a safety cap only; the run stops after the first plan.
            stop_if_no_tool_calls: Whether to stop when a turn makes no tool
                call. Defaults to `True` for planning (see above).
            kwargs: Additional parameters for the AI interface.
        """
        # TODO(lemeb): use the provider finish/stop reason, not this heuristic.
        # `stop_if_no_tool_calls` only infers "done" from the absence of tool
        # calls; the robust signal is the provider's own finish/stop reason
        # (OpenAI `finish_reason`, Anthropic `stop_reason`, etc.).
        # CTUS-74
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
            stop_if_no_tool_calls=stop_if_no_tool_calls,
            **kwargs,
        )

    @override
    def make_prompt(
        self,
        *,
        conversation_history: Collection[ConversationAIMessage] = (),
        conversation_history_id: str | None = None,
        conversation_history_system_message: SystemAIMessage | None = None,
        previous_response: AIResponse | None = None,
        new_messages: list[ConversationAIMessage] | None = None,
    ) -> AIPrompt:
        """Make the prompt for the AI interface.

        The prompt is assembled from the following elements:

        * The task definition.
        * The variables.
        * The action docstrings.

        Args:
            conversation_history: The conversation history.
            conversation_history_id: The conversation history ID.
            conversation_history_system_message: The conversation history's
                system message.
            previous_response: The previous response.
            new_messages: The new messages.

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
