"""AI Interface."""

import json
from typing import TypeAlias

from openai.types.chat import (
    ChatCompletionToolParam,
)

from conatus._types import FunctionDefinition
from conatus.actions.action import Action
from conatus.actions.json_schema import generate_openai_json_schema
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from conatus.agents.task import AgentTask
from conatus.models.base import BaseAIModel
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
    ComputerUseAction,
)
from conatus.models.retrieval import get_model_from_name
from conatus.runtime.state import RuntimeState
from conatus.utils.common_types import (
    JSONType,
)
from conatus.utils.errors import NoAvailableActionsError

# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53

ToolCalls: TypeAlias = list[tuple[str, dict[str, JSONType]]]
"""Type for tool calls.

Format: [(tool_name, {arg_name: arg_value})]
"""


class AIInterface:
    """The interface between the agent runtime and LLMs."""

    available_actions: list[Action]
    """The actions available to the agent at the start of the step."""

    formatted_compatibility_matrix: dict[str, dict[str, list[str]]]
    """The formatted compatibility matrix for the agent."""

    openai_schemas: dict[str, tuple[bool, FunctionDefinition]]
    """The OpenAI JSON schemas for the agent."""

    prompt: AIPrompt
    """The prompt for the agent."""

    model: BaseAIModel
    """The model to use for the agent."""

    raw_response: AIResponse | None = None
    """The raw response from the LLM."""

    @staticmethod
    def get_openai_schemas(
        available_actions: list[Action],
        formatted_compatibility_matrix: dict[str, dict[str, list[str]]],
    ) -> dict[str, tuple[bool, FunctionDefinition]]:
        """Get the OpenAI JSON schemas for the agent.

        Args:
            available_actions: The actions available to the agent.
            formatted_compatibility_matrix: The formatted compatibility matrix
                for the agent.

        Returns:
            The OpenAI JSON schemas for the agent.
        """
        openai_schemas: dict[str, tuple[bool, FunctionDefinition]] = {}
        for a in available_actions:
            json_schema = generate_pydantic_json_schema_model(
                function_info=a.function_info,
                compatible_variables=formatted_compatibility_matrix[a.name],
                use_test_variables_if_none=False,
            )
            openai_schemas[a.name] = (
                a.strict_mode,
                generate_openai_json_schema(
                    json_schema_pydantic_model=json_schema,
                    strict_mode=a.strict_mode,
                ),
            )
        return openai_schemas

    def __init__(
        self,
        *,
        task: AgentTask,
        model: BaseAIModel | str,
        state: RuntimeState,
        available_actions: list[Action],
        unavailable_actions: list[Action],
        formatted_compatibility_matrix: dict[str, dict[str, list[str]]],
    ) -> None:
        """Initialize the agent AI interface.

        Args:
            task: The task to perform.
            model: The model to use for the agent.
            state: The state of the agent.
            available_actions: The actions available to the agent.
            unavailable_actions: The actions unavailable to the agent.
            formatted_compatibility_matrix: The formatted compatibility matrix
                for the agent.

        Raises:
            NoAvailableActionsError: If no actions are available.
        """
        _ = task, state, unavailable_actions
        if len(available_actions) == 0:
            msg = (
                "No available actions. This is likely due to the fact that "
                "you did not provide any variables that are required by the "
                "actions."
            )
            raise NoAvailableActionsError(msg)
        openai_schemas = self.get_openai_schemas(
            available_actions, formatted_compatibility_matrix
        )

        prompt = AIPrompt()
        self.available_actions = available_actions
        self.formatted_compatibility_matrix = formatted_compatibility_matrix
        self.openai_schemas = openai_schemas
        self.prompt = prompt
        if isinstance(model, BaseAIModel):
            self.model = model
        else:
            self.model = get_model_from_name(model)

    @property
    def openai_schema_dump(self) -> str:
        """Dump the OpenAI schema."""
        openai_schemas_as_list = [s for _, s in self.openai_schemas.values()]
        return "\n".join(
            json.dumps(s, indent=4) for s in openai_schemas_as_list
        )

    def format_schemas_for_openai_tools(self) -> list[ChatCompletionToolParam]:
        """Format the schemas for OpenAI tools.

        Returns:
            The formatted schemas for OpenAI tools.
        """
        return [
            ChatCompletionToolParam(
                type="function",
                function={
                    "name": s["name"],
                    "description": s["description"],
                    "parameters": s["parameters"],
                    "strict": s["strict"],
                },
            )
            for _, s in self.openai_schemas.values()
        ]

    @staticmethod
    def retrieve_tool_calls(
        response: AIResponse,
    ) -> list[AIToolCall | ComputerUseAction]:
        """Retrieve the tool calls from the response.

        Args:
            response: The response from the LLM.

        Returns:
            The tool calls from the response.
        """
        return response.tool_calls

    @staticmethod
    def retrieve_scratchpad_entries(
        response: AIResponse,
    ) -> list[str]:
        """Retrieve the scratchpad entries from the response.

        Args:
            response: The response from the LLM.

        Returns:
            The scratchpad entries from the response.
        """
        return [
            entry.split("</scratchpad_entry>")[0].strip()
            for entry in response.message_received.all_text.split(
                "<scratchpad_entry>"
            )
        ]

    def run_one_step(self) -> AIResponse:
        """Run one step.

        Returns:
            The response from the AI.
        """
        response = self.model.call(
            prompt=self.prompt,
        )
        self.raw_response = response
        return response
