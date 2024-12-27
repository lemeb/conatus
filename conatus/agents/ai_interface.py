"""AI Interface."""

from openai.types.chat.chat_completion import ChatCompletion
from openai.types.shared_params.function_definition import FunctionDefinition

from conatus.actions.action import Action
from conatus.agents.models.open_ai import OpenAIModel
from conatus.agents.prompt import Prompt
from conatus.agents.runtime import AgentRuntime
from conatus.agents.task import AgentTask
from conatus.utils.common_types import (
    ArbitraryBaseModel,
    JSONType,
)
from conatus.utils.errors import (
    NoAvailableActionsError,
)


class AIInterface(ArbitraryBaseModel):
    """The interface between the agent runtime and LLMs."""

    available_actions: list[Action]
    """The actions available to the agent at the start of the step."""

    runtime: AgentRuntime
    """The runtime of the agent."""

    formatted_compatibility_matrix: dict[str, dict[str, list[str]]]
    """The formatted compatibility matrix for the agent."""

    openai_schemas: dict[str, tuple[bool, FunctionDefinition]]
    """The OpenAI JSON schemas for the agent."""

    prompt: Prompt
    """The prompt for the agent."""

    model: OpenAIModel
    """The model to use for the agent."""

    raw_response: ChatCompletion | None = None
    """The raw response from the LLM."""

    def submit_llm_responses_to_runtime(
        self, llm_responses: list[tuple[str, dict[str, JSONType]]]
    ) -> None:
        """Submit the LLM responses to the runtime."""
        self.runtime.process_llm_responses(llm_responses)

    def __init__(
        self,
        task: AgentTask,
        runtime: AgentRuntime,
        model: OpenAIModel,
    ) -> None:
        """Initialize the agent AI interface.

        Args:
            task: The task to perform.
            runtime: The runtime of the agent.
            model: The model to use for the agent.

        Raises:
            NoAvailableActionsError: If no actions are available.
        """
        if len(runtime.available_actions) == 0:
            msg = (
                "No available actions. This is likely due to the fact that "
                "you did not provide any variables that are required by the "
                "actions."
            )
            raise NoAvailableActionsError(msg)
        available_actions = runtime.available_actions
        unavailable_actions = runtime.unavailable_actions
        variables = runtime.variables
        formatted_compatibility_matrix = (
            runtime.format_compatibility_matrix_for_json_schema()
        )
        openai_schemas = self.get_openai_schemas(
            available_actions, formatted_compatibility_matrix
        )

        prompt = Prompt(
            task=task,
            available_actions=available_actions,
            unavailable_actions=unavailable_actions,
            variables=variables,
            state=runtime.state,
        )
        data = {
            "available_actions": available_actions,
            "runtime": runtime,
            "formatted_compatibility_matrix": formatted_compatibility_matrix,
            "openai_schemas": openai_schemas,
            "prompt": prompt,
            "model": model,
        }
        super().__init__(**data)
