"""AI interface for planning a task."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING

from conatus.agents.ai_interfaces.base import (
    BaseAIInterfaceWithTask,
)
from conatus.models.inputs_outputs.prompt import AIPrompt

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from collections.abc import Collection

    from conatus.models.inputs_outputs.messages import (
        ConversationAIMessage,
        SystemAIMessage,
    )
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


class PlanningAIInterface(BaseAIInterfaceWithTask):
    """AI interface for planning a task.

    The prompt asks the AI to plan the [`Task`][conatus.tasks.default.Task],
    and to give some instructions on how to execute it. These instructions can
    be used by the [`ExecutionAIInterface`
    ][conatus.agents.ai_interfaces.execution.ExecutionAIInterface] to execute
    the task.

    A few notes:

    1. We will use, when possible, reasoning models to plan the task. For more
       information on which model is selected for each provider, see the
       [`default_model_name`
       ][conatus.models.base.BaseAIModel.default_model_name] implementation
       for [OpenAI
       ][conatus.models.open_ai.open_ai.OpenAIModel.default_model_name],
       [Anthropic
       ][conatus.models.anthropic.anthropic.AnthropicAIModel.default_model_name],
       and [Google
       ][conatus.models.google.google.GoogleAIModel.default_model_name].

    2. The prompt is assembled from the following elements:

       * The task definition.
       * The variables (which, for now, do not include images).
       * The action docstrings (since they will not be given as tool schemas).

    3. We do not expect any structured output from the AI, so the payload
       returned by the [`run`
       ][conatus.agents.ai_interfaces.base.BaseAIInterface.run] method will
       have a string result.

    ```python
    from conatus import task, browsing_actions
    from conatus.io.file import FileWriter
    from conatus.agents.ai_interfaces.planning import PlanningAIInterface
    from conatus.utils.callable_parsing.runtime import generate_state_and_runtime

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
