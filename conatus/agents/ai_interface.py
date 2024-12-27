"""AI Interface."""

import json
from typing import TYPE_CHECKING

from openai.types.chat.chat_completion import ChatCompletion
from openai.types.chat.chat_completion_tool_param import ChatCompletionToolParam
from openai.types.shared_params.function_definition import FunctionDefinition

from conatus.actions.action import Action
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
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
    NoToolCallsError,
)

if TYPE_CHECKING:
    from openai.types.chat.chat_completion_message_tool_call import (
        ChatCompletionMessageToolCall,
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
            a._pydantic_models.json_schema = (  # pyright: ignore[reportPrivateUsage] # noqa: SLF001
                generate_pydantic_json_schema_model(
                    a._function_info,  # pyright: ignore[reportPrivateUsage] # noqa: SLF001
                    compatible_variables=formatted_compatibility_matrix[a.name],
                )
            )
            openai_schemas[a.name] = (
                a.strict_mode,
                a.get_openai_schema(strict_mode=a.strict_mode),
            )
        return openai_schemas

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
                function=s,
            )
            for _, s in self.openai_schemas.values()
        ]

    @staticmethod
    def retrieve_tool_calls(
        response: ChatCompletion,
    ) -> list[tuple[str, dict[str, JSONType]]]:
        """Retrieve the tool calls from the response.

        Args:
            response: The response from the LLM.

        Returns:
            The tool calls from the response.

        Raises:
            NoToolCallsError: If no tool calls are found in the response.
        """
        tool_calls: list[ChatCompletionMessageToolCall] | None = (
            response.choices[0].message.tool_calls
        )
        if not tool_calls or len(tool_calls) == 0:
            msg = "No tool calls found in the response."
            raise NoToolCallsError(msg)
        processed_tool_calls: list[tuple[str, dict[str, JSONType]]] = []
        for tool_call in tool_calls:
            args_as_json: dict[str, JSONType] = json.loads(
                tool_call.function.arguments
            )
            processed_tool_calls.append((tool_call.function.name, args_as_json))
        return processed_tool_calls

    @staticmethod
    def retrieve_scratchpad_entries(
        response: ChatCompletion,
    ) -> list[str]:
        """Retrieve the scratchpad entries from the response.

        Args:
            response: The response from the LLM.

        Returns:
            The scratchpad entries from the response.
        """
        if response.choices[0].message.content is None:
            return []
        return [
            entry.split("</scratchpad_entry>")[0].strip()
            for entry in response.choices[0].message.content.split(
                "<scratchpad_entry>"
            )
        ]

    def run_one_step(self) -> None:
        """Run one step."""
        response = self.model.call_one_step(
            self.prompt, self.format_schemas_for_openai_tools()
        )
        self.raw_response = response
        tool_calls = self.retrieve_tool_calls(response)
        scratchpad_entries = self.retrieve_scratchpad_entries(response)
        self.submit_llm_responses_to_runtime(tool_calls)
        self.runtime.state.scratchpad.extend(scratchpad_entries)
