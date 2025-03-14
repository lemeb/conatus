"""AgentRun class."""

import json
import sys
from collections import OrderedDict
from collections.abc import Iterable

from conatus._types import ParamType
from conatus.agents.ai_interface import AIInterface
from conatus.agents.runs.base import (
    BaseGenericAgentRun,
    RunResult,
)
from conatus.agents.task import AgentTask
from conatus.io.file import FileWriter
from conatus.models.inputs_outputs.messages import (
    AIMessage,
    AssistantAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.inputs_outputs.usage import CompletionUsage
from conatus.runtime.instruction import RuntimeJSONInstruction
from conatus.runtime.runtime import Runtime
from conatus.runtime.variable import RuntimeVariable
from conatus.tasks.config import ConsolidatedTaskConfig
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

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


class AgentRun(BaseGenericAgentRun[Runtime]):
    """Default implementation of the `AgentRun` class."""

    writer: FileWriter
    current_step: int

    ai_interface: AIInterface
    """The AI interface of the agent."""

    runtime: Runtime
    """The runtime of the agent."""

    runtime_cls: type[Runtime] = Runtime
    """The class to use for the runtime of the agent."""

    task: AgentTask
    """The task of the agent."""

    config: ConsolidatedTaskConfig
    """The configuration of the runs of the agent."""

    def _get_ai_interfaces(self) -> dict[str, type[AIInterface]]:
        """Get the AI interfaces of the agent.

        This method is meant to be called during `__init__`, and is meant
        to return a fresh copy of the `ai_interfaces` attribute. This
        ensures that the attribute is not shared between instances.

        Returns:
            The AI interfaces of the agent.
        """
        # This method is an instance method, so you can use other
        # class attributes if you want.
        _ = self
        return {"default": AIInterface}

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
            model=self.config.preferred_model,
            state=self.runtime.state,
            available_actions=self.runtime.available_actions,
            unavailable_actions=self.runtime.unavailable_actions,
            formatted_compatibility_matrix=formatted_compatibility_matrix,
        )

    def __init__(
        self,
        task: AgentTask,
        starting_variables: dict[str, ParamType]
        | OrderedDict[str, RuntimeVariable]
        | None,
        config: ConsolidatedTaskConfig,
    ) -> None:
        """Initializing the run."""
        self.writer = FileWriter()
        self.current_step = 0
        self.task = task
        self.config = config

        # Convert the inputs to starting variables for the runtime
        self.runtime = self.runtime_cls(
            starting_variables=starting_variables,
            actions=self.task.actions,
            config=config,
        )
        self.ai_interface = self._new_ai_interface()
        super().__init__(
            task=task,
            starting_variables=starting_variables or {},
            config=config,
            ai_interfaces=self._get_ai_interfaces(),
        )

    def _pretty_print_step(self, ai_response: AIResponse) -> None:
        print_h3("AI response")
        if ai_response.message_received.all_text:
            print_body(ai_response.message_received.all_text, limit=1000)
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
            py_call_str = instruction.code()
            logger.debug(f"Executing Python call: {py_call_str}")
            print_h4(f"Instruction #{i + 1}")
            print_kv("* Instruction (formatted like Python code)", py_call_str)
            # TODO(lemeb): Make this code compatible with the execution of
            # actual Python code
            # CTUS-62
            if (
                isinstance(instruction, RuntimeJSONInstruction)
                and len(instruction.returns) > 0
            ):
                results_names = [r[0] for r in instruction.returns]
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
        _ = self.runtime.run(
            code_snippets=ai_response.code_snippets,
            tool_calls=ai_response.tool_calls,
        )
        self._pretty_print_step(ai_response)
        self.ai_interface = self._new_ai_interface()

    @override
    def run(self) -> RunResult:
        """Run the agent.

        Returns:
            The result of the run.
        """
        self.run_step()
        return RunResult(
            raw_result=self.runtime.state.variables,
            recipe=self.runtime.state.last_step.instructions,
        )

    def write_messages(
        self,
        *,
        prompt: AIPrompt,
        messages_sent: Iterable[AIMessage],
        message_received: AssistantAIMessage,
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
                "messages_received": message_received,
                "usage": usage,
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

    @override
    def write(self) -> None:
        """Write the result of the run to a file."""
        raise NotImplementedError
