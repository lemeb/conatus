"""Base abstract agent class."""
# pyright: reportImportCycles=false

from __future__ import annotations

import sys
from abc import ABC, abstractmethod
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from conatus.agents.ai_interfaces.computer_use import ComputerUseAIInterface
from conatus.agents.ai_interfaces.execution import ExecutionAIInterface
from conatus.agents.ai_interfaces.planning import PlanningAIInterface
from conatus.io.file import FileWriter, OutputType
from conatus.recipes.recipe import Recipe
from conatus.runtime.state import RuntimeState, RuntimeStateStep
from conatus.tasks.run import CompleteRunData, RunData
from conatus.utils.logger import logger

if sys.version_info >= (3, 13):
    pass  # pyright: ignore[reportUnreachable]
else:  # pragma: no cover
    pass

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53

if TYPE_CHECKING:
    from conatus._types import SimpleDict
    from conatus.agents.ai_interfaces.base import BaseAIInterface
    from conatus.models.config import ModelConfig
    from conatus.models.inputs_outputs.messages import ConversationAIMessage
    from conatus.models.inputs_outputs.response import AIResponse
    from conatus.runtime.runtime import Runtime
    from conatus.runtime.variable import RuntimeVariable
    from conatus.tasks.config import ConsolidatedTaskConfig
    from conatus.tasks.definition import TaskDefinition


def initialize_ai_interfaces_dictionary(
    default: dict[str, type[BaseAIInterface]] | None = None,
) -> dict[str, type[BaseAIInterface]]:
    """Get the AI interfaces.

    This is a helper function to make the `ai_interfaces` field of the
    [`BaseAgent`][conatus.agents.base.BaseAgent] class compatible with
    the `default_factory` argument of the `field` function.

    Feel free to use this function in your own classes; that way, you ensure
    that the `ai_interfaces` attribute of your class is always a dictionary,
    and that the underlying dictionary is not shared across instances of
    the same class.

    XXXX Example

    Args:
        default: The default AI interfaces.

    Returns:
        The AI interfaces.
    """
    return default or {}


# TODO(lemeb): Add more flexibility to pass a 'FileWriter'
# CTUS-68


class BaseAgent(ABC):
    """Abstract agent class."""

    definition: TaskDefinition
    config: ConsolidatedTaskConfig
    ai_interfaces: dict[str, type[BaseAIInterface]]
    mock_responses: list[AIResponse] | None = None
    previous_runs: list[RunData] = field(default_factory=list[RunData])
    model_config: ModelConfig | SimpleDict | None = None
    cost: float = 0.0

    def __init__(
        self,
        definition: TaskDefinition,
        config: ConsolidatedTaskConfig,
        *,
        ai_interfaces: dict[str, type[BaseAIInterface]] | None = None,
        mock_responses: list[AIResponse] | None = None,
        previous_runs: list[RunData] | None = None,
        model_config: ModelConfig | SimpleDict | None = None,
        cost: float | None = None,
    ) -> None:
        """Initialize the agent.

        Args:
            definition: The definition of the task.
            config: The configuration of the task.
            ai_interfaces: The AI interfaces.
            mock_responses: The mock responses.
            previous_runs: The previous runs.
            model_config: The model configuration.
            cost: The cost of the agent.
        """
        self.definition = definition
        self.config = config
        self.ai_interfaces = ai_interfaces or {}
        self.mock_responses = mock_responses
        self.previous_runs = previous_runs or []
        self.model_config = model_config
        self.cost = cost or 0.0

    def filter_output_variables(
        self, state: RuntimeState
    ) -> dict[str, RuntimeVariable]:
        """Filter the output variables.

        At the end of a run, the state should contain the output variables.
        This method allows to return a dictionary with only the output
        variables.

        Args:
            state: The state of the agent.

        Returns:
            The filtered output variables.

        Raises:
            ValueError: If the state does not contain one of the output
                variables.
        """
        candidate_output_variables = {
            k: v
            for k, v in state.variables.items()
            if k in self.definition.outputs
        }
        missing_output_variables = set(self.definition.outputs) - set(
            candidate_output_variables
        )
        if missing_output_variables:
            msg = (
                "The state does not contain the following output variables: "
                f"{missing_output_variables}"
            )
            raise ValueError(msg)
        return candidate_output_variables

    @abstractmethod
    def run(self, runtime: Runtime, run_writer: FileWriter) -> CompleteRunData:
        """Run the agent.

        Args:
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The data of the run.
        """


class DefaultAgent(BaseAgent):
    """Default agent."""

    cost: float = 0.0

    @override
    def run(self, runtime: Runtime, run_writer: FileWriter) -> CompleteRunData:
        """Run the agent.

        Args:
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The data of the run.
        """
        logger.info("Running DefaultAgent")
        logger.info("Starting with the planning phase")
        planning_ai_interface = PlanningAIInterface(
            runtime=runtime,
            task_definition=self.definition,
            task_config=self.config,
            model_config={
                "stdout_mode": "preview",
            },
            run_writer=run_writer,
        )
        instructions_ai_response = planning_ai_interface.run()
        if instructions_ai_response.cost != -1:
            self.cost += instructions_ai_response.cost
        i = 0
        max_turns = self.config.max_turns
        execution_ai_interface = ExecutionAIInterface(
            runtime=runtime,
            task_definition=self.definition,
            task_config=self.config,
            instructions=instructions_ai_response.message_received.all_text,
            model_config={
                "stdout_mode": "preview",
                "truncation": "auto",
                "model_name": "gpt-4o",
            },
            computer_use_mode=False,
            run_writer=run_writer,
            stores_history=True,
            interface_run_count=i,
        )
        new_messages: list[ConversationAIMessage] = []
        previous_messages_id: str | None = None
        execution_ai_response: AIResponse | None = None
        while (not runtime.is_terminated) and (i < max_turns):
            execution_ai_response = execution_ai_interface.run(
                new_messages=new_messages or None,
                previous_response=execution_ai_response,
                previous_messages_id=previous_messages_id,
            )
            run_writer.write(
                data=execution_ai_response.to_markdown(),
                file_name=f"execution_ai_interaction_{i}.txt",
                output_type=OutputType.LOG,
            )
            if execution_ai_response.cost != -1:
                self.cost += execution_ai_response.cost
            _, tool_responses = runtime.run(
                execution_ai_response.code_snippets,
                execution_ai_response.tool_calls,
            )
            new_messages = [*tool_responses]
            previous_messages_id = execution_ai_response.uid

            i += 1
        results = self.filter_output_variables(runtime.state)
        complete_run_data = CompleteRunData(
            result=OrderedDict(results),
            recipe=Recipe(
                steps=list[RuntimeStateStep](runtime.state.steps.values()),
                actions=runtime.actions,
            ),
            complete=True,
            cost=self.cost,
        )
        recipe_code = complete_run_data.recipe.to_code(self.definition)
        if recipe_code is None:
            return complete_run_data
        run_writer.write(
            data=recipe_code,
            file_name="recipe.py",
            output_type=OutputType.OUT,
        )
        return complete_run_data


@dataclass
class CUAgent(BaseAgent):
    """Computer use agent."""

    cost: float = 0.0

    @override
    def run(self, runtime: Runtime, run_writer: FileWriter) -> CompleteRunData:
        """Run the agent.

        Args:
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The data of the run.
        """
        cu_interface = ComputerUseAIInterface(
            runtime=runtime,
            task_definition=self.definition,
            task_config=self.config,
            model_config={
                "stdout_mode": "preview",
                "model_name": "o1",
                "max_tokens": 10000,
                "truncation": "auto",
            },
            computer_use_mode=False,
            only_keep_one_computer_use_environment=False,
            run_writer=run_writer,
            stores_history=False,
        )
        max_turns = 10
        responses_list: list[ConversationAIMessage] = []
        previous_messages_id: str | None = None
        i = 0
        while (not runtime.is_terminated) and (i < max_turns):
            cu_response = cu_interface.run(
                new_messages=responses_list or None,
                previous_messages_id=previous_messages_id,
            )
            _, responses = runtime.run(
                cu_response.code_snippets, cu_response.tool_calls
            )
            previous_messages_id = cu_response.uid
            responses_list = [*responses]
            i += 1
            self.cost += cu_response.cost
        results = self.filter_output_variables(runtime.state)
        return CompleteRunData(
            result=OrderedDict(results),
            recipe=Recipe(
                steps=list[RuntimeStateStep](runtime.state.steps.values()),
                actions=runtime.actions,
            ),
            complete=True,
            cost=self.cost,
        )


class MockAgent(DefaultAgent):
    """Mock agent."""

    @override
    def run(self, runtime: Runtime, run_writer: FileWriter) -> CompleteRunData:
        """Run the agent.

        Args:
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The data of the run.

        Raises:
            ValueError: If the mock responses are not set.
        """
        _ = run_writer
        if self.mock_responses is None:
            msg = "Mock responses are not set"
            raise ValueError(msg)
        for mock_response in self.mock_responses:
            _, _ = runtime.run(
                mock_response.code_snippets, mock_response.tool_calls
            )
        results = self.filter_output_variables(runtime.state)
        return CompleteRunData(
            result=OrderedDict(results),
            recipe=Recipe(
                steps=list[RuntimeStateStep](runtime.state.steps.values())
            ),
        )
