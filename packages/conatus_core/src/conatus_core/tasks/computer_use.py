"""Tasks related to computer use."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from conatus_actions.starter_packs import browsing_actions
from conatus_browser.browser.simple import SimpleBrowser

from conatus_core.agents.base import BaseAgent, CUAgent
from conatus_core.tasks.base import BaseTask, Ps, R

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if TYPE_CHECKING:
    from conatus_common.io.file import FileWriter
    from toolforge.starter_packs import ActionStarterPack

    from conatus_core.runtime.runtime import Runtime
    from conatus_core.runtime.state import RuntimeState
    from conatus_core.tasks.run import CompleteRunData


class SimpleVisibleBrowsingTask(BaseTask[R, Ps]):
    """A task that uses computer use."""

    agent_cls: type[BaseAgent[R, Ps]] = CUAgent

    agent: CUAgent[R, Ps]  # pyright: ignore[reportIncompatibleVariableOverride]

    @override
    def additional_actions(self) -> ActionStarterPack:
        return browsing_actions

    @override
    def prepare_state_and_runtime(
        self, state: RuntimeState, runtime: Runtime
    ) -> tuple[RuntimeState, Runtime]:
        """Prepare the state and runtime for the task.

        This method can be overridden by the user in the task class.

        Args:
            state: The state of the agent.
            runtime: The runtime of the agent.

        Returns:
            The state and runtime of the agent.
        """
        browser = SimpleBrowser(
            headless=False,
            config={
                "context": {
                    "initial_viewport": (1500, 1500),
                }
            },
        )
        browser = browser.goto("https://bing.com")
        _ = runtime.import_variable(browser)
        return state, runtime

    def _run(self, runtime: Runtime, run_writer: FileWriter) -> CompleteRunData:
        """Run the task.

        We will use the agent to navigate to a website, and then we will
        use the mouse to click on a button.

        Args:
            runtime: The runtime.
            run_writer: The run writer.

        Returns:
            The complete run data.
        """
        return self.agent.run(runtime=runtime, run_writer=run_writer)
