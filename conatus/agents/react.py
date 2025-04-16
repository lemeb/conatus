"""Simple, ReAct-style agent."""

from __future__ import annotations

import sys
from collections import OrderedDict
from typing import TYPE_CHECKING

from conatus.agents.ai_interfaces.react import ReactAIInterface
from conatus.agents.base import BaseAgent
from conatus.recipes.recipe import Recipe
from conatus.tasks.run import CompleteRunData
from conatus.utils.logger import logger

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from conatus.io.file import FileWriter
    from conatus.runtime.runtime import Runtime


class ReactAgent(BaseAgent):
    """Simple, React-style agent."""

    @override
    def run(self, runtime: Runtime, run_writer: FileWriter) -> CompleteRunData:
        """Run the ReAct agent.

        Args:
            runtime: The runtime of the agent.
            run_writer: The writer to use for the run.

        Returns:
            The complete run data.
        """
        self.cost: float = 0.0
        logger.info("Running ReAct agent")
        interface = ReactAIInterface(
            runtime=runtime,
            task_definition=self.definition,
            task_config=self.config,
            run_writer=run_writer,
        )
        run_result = interface.run_until_done()
        results = self.filter_output_variables(run_result["state"])
        return CompleteRunData(
            result=OrderedDict(results),
            recipe=Recipe(
                steps=list(runtime.state.steps.values()),
                actions=runtime.actions,
            ),
            complete=True,
            cost=run_result["cost"],
        )
