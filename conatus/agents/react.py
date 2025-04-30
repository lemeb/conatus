"""Simple, ReAct-style agent."""

from __future__ import annotations

import sys
from collections import OrderedDict
from typing import TYPE_CHECKING

from conatus.agents.ai_interfaces.planning import PlanningAIInterface
from conatus.agents.ai_interfaces.react import ReactAIInterface
from conatus.io.file import FileWriter, OutputType
from conatus.agents.base import Agent, Ps, R
from conatus.recipes.recipe import Recipe
from conatus.runtime.state import RuntimeStateStep
from conatus.tasks.run import CompleteRunData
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
    from conatus.runtime.runtime import Runtime


class ReactAgent(Agent[R, Ps]):
    """Simple, React-style agent."""

    cost: float = 0.0

    @override
    def run(
        self, runtime: Runtime, run_writer: FileWriter | None
    ) -> CompleteRunData:
        """Run the agent.

        Args:
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run. This writer will be used
                to write down logs related to the run.

        Returns:
            The data of the run.
        """
        logger.info("Running ReactAgent")
        logger.info("Starting with the planning phase")
        planning_ai_interface = PlanningAIInterface(
            runtime=runtime,
            task_definition=self.definition,
            task_config=self.config,
            run_writer=run_writer,
        )
        planning_payload = planning_ai_interface.run()
        if planning_payload.cost != -1:
            self.cost += planning_payload.cost
        execution_ai_interface = ReactAIInterface(
            runtime=runtime,
            task_definition=self.definition,
            task_config=self.config,
            instructions=planning_payload.result,
            computer_use_mode=False,
            run_writer=run_writer,
        )
        execution_payload = execution_ai_interface.run()
        if execution_payload.cost != -1:
            self.cost += execution_payload.cost

        final_state = execution_payload.state
        results = self.filter_output_variables(final_state)
        complete_run_data = CompleteRunData(
            result=OrderedDict(results),
            recipe=Recipe(
                steps=list[RuntimeStateStep](final_state.steps.values()),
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
