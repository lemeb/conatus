"""AgentRun class."""

import json
from collections import OrderedDict

from openai.types.chat.chat_completion_message import ChatCompletionMessage
from openai.types.chat.chat_completion_message_param import (
    ChatCompletionMessageParam,
)
from openai.types.completion_usage import CompletionUsage

from conatus.actions.utils.type_hint_handling import ParamType
from conatus.agents.ai_interface import AIInterface, AIResponse
from conatus.agents.models.open_ai import OpenAIModel
from conatus.agents.prompt import Prompt
from conatus.agents.runs.base import (
    BaseGenericAgentRun,
)
from conatus.agents.runs.config import RunConfig
from conatus.agents.runtime import AgentRuntime
from conatus.agents.state import AgentVariable
from conatus.agents.task import AgentTask
from conatus.io.file import FileWriter
from conatus.utils.logger import logger
from conatus.utils.printshop import (
    blue,
    print_body,
    print_grey,
    print_h2,
    print_h3,
    print_h4,
    print_kv,
)

# class DefaultStepByStepAgentRun(BaseStepByStepAgentRun):
#     """Default step-by-step agent run."""
#
#     def run_step(self) -> None:
#         """Run a step of the agent."""
#         raise NotImplementedError


class AgentRun(BaseGenericAgentRun[AgentRuntime]):
    """AgentRun class."""

    writer: FileWriter
    current_step: int

    ai_interface: AIInterface
    """The AI interface of the agent."""

    runtime: AgentRuntime
    """The runtime of the agent."""

    runtime_cls: type[AgentRuntime]
    """The class to use for the runtime of the agent."""

    task: AgentTask
    """The task of the agent."""

    model: OpenAIModel
    """The model of the agent."""

    def _new_ai_interface(self) -> AIInterface:
        """Create a new AI interface.

        Returns:
            The new AI interface.
        """
        formatted_compatibility_matrix = (
            self.runtime.format_compatibility_matrix_for_json_schema()
        )
        return AIInterface(
            task=self.task,
            model=self.model,
            state=self.runtime.state,
            available_actions=self.runtime.available_actions,
            unavailable_actions=self.runtime.unavailable_actions,
            formatted_compatibility_matrix=formatted_compatibility_matrix,
        )

    def __init__(
        self,
        task: AgentTask,
        starting_variables: dict[str, ParamType]
        | list[ParamType]
        | OrderedDict[str, AgentVariable]
        | None,
        config: RunConfig,
    ) -> None:
        """Initializing the run."""
        self.writer = FileWriter()
        self.current_step = 0
        self.task = task
        self.model = config.default_model

        # Convert the inputs to starting variables for the runtime
        self.runtime = self.runtime_cls(
            starting_variables=starting_variables,
            actions=self.task.actions,
            config=config,
        )
        self.ai_interface = self._new_ai_interface()

    def _pretty_print_step(self, ai_response: AIResponse) -> None:
        print_h3("AI response")
        if ai_response.message_received.content:
            print_body(ai_response.message_received.content, limit=1000)
        else:
            print_grey("The AI did not return any text message.")
        print_h3("Instructions")
        if len(ai_response.tool_calls) > 0:
            print_body(
                "The AI decided to use actions,"
                " resulting in the following instructions:"
            )
        else:
            print_grey("The AI did not decide to use any actions at this step.")

        for i, instruction in enumerate(
            self.runtime.state.last_step.instructions
        ):
            py_call_str = instruction.print_as_python_call()
            logger.debug(f"Executing Python call: {py_call_str}")
            print_h4(f"Instruction #{i + 1}")
            print_kv("* Instruction (formatted like Python code)", py_call_str)
            if len(instruction.results) > 0:
                results_names = [r[0] for r in instruction.results]
                results_values = {
                    k: self.runtime.state.variables[k].value
                    for k in results_names
                }
                for k, v in results_values.items():
                    print_kv("* Variable modified", k)
                    print_grey(f"* Value of {k}: {v}")
                logger.debug(f"Results: {results_values}")

    def increment_step(self) -> None:
        """Increment the step."""
        self.current_step += 1
        self.runtime.state.step_count = self.current_step

    def run_step(self) -> None:
        """Run a step of the agent."""
        logger.debug(f"Running step {self.current_step}")
        logger.debug("Sending messages to OpenAI...")
        print_h2(blue(f"-- Step {self.current_step} --"))
        print_body("Sending messages to the AI...")
        ai_response = self.ai_interface.run_one_step()
        self.increment_step()
        # NOTE: We might want to print the scratchpad entries here
        self.write_messages(
            prompt=self.ai_interface.prompt,
            messages_sent=ai_response.messages_sent,
            message_received=ai_response.message_received,
            usage=ai_response.usage,
        )
        self.runtime.process_llm_responses(ai_response.tool_calls)
        self._pretty_print_step(ai_response)
        self.runtime.state.scratchpad.extend(ai_response.scratchpad_entries)
        self.ai_interface = self._new_ai_interface()

    def run(self) -> None:
        """Run the agent."""
        self.run_step()

    def write_messages(
        self,
        *,
        prompt: Prompt,
        messages_sent: list[ChatCompletionMessageParam],
        message_received: ChatCompletionMessage,
        usage: CompletionUsage | None,
    ) -> None:
        """Write the messages to the file.

        Args:
            prompt: The prompt to write.
            messages_sent: The messages sent to the LLM.
            message_received: The messages received from the LLM.
            usage: The usage information from the LLM.
        """
        messages_as_json = json.dumps(
            {
                "messages_sent": messages_sent,
                "messages_received": message_received.model_dump(),
                "usage": usage.model_dump() if usage is not None else None,
            },
            indent=4,
        )
        self.writer.write(
            data=messages_as_json,
            file_name=f"ai_response_step_{self.current_step}.json",
        )
        self.writer.write(
            data=repr(prompt),
            file_name=f"prompt_step_{self.current_step}.xml",
        )

    def write(self) -> None:
        """Write the result of the run to a file."""
        raise NotImplementedError
