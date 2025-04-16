"""Simple, React-style AI interface."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import TYPE_CHECKING, Literal

from conatus.agents.ai_interfaces.base import BaseAIInterface
from conatus.models.inputs_outputs.messages import (
    ConversationAIMessage,
    SystemAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.utils.logger import logger
from conatus.utils.run_async import run_async

if sys.version_info >= (3, 12):
    from typing import TypedDict, override
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
        override,
    )

if TYPE_CHECKING:
    from conatus.models.inputs_outputs.response import AIResponse
    from conatus.runtime.state import RuntimeState

THIS_FOLDER: Path = Path(__file__).parent
CONTEXT_MESSAGE = (
    THIS_FOLDER.parent / "prompts" / "system" / "react_dev_message.txt"
).read_text()

AIInterfaceRunFinishReason = Literal["max_turns", "terminated", "error"]


class AIInterfaceRunResult(TypedDict):
    """The result of a run of an AI interface."""

    state: RuntimeState
    cost: float
    finish_reason: AIInterfaceRunFinishReason


class ReactAIInterface(BaseAIInterface[None]):
    """Simple, React-style AI interface."""

    interface_name: str = "react_interface"

    def make_system_message(self) -> SystemAIMessage:
        """Make the system message for the AI interface.

        Returns:
            The system message for the AI interface.
        """
        task_definition = self.get_task_definition_xml()
        starting_variables = self.get_starting_variables_xml(
            include_images=False
        )

        return SystemAIMessage(
            content=(
                CONTEXT_MESSAGE
                + "\n\n"
                + "Here's the general task for you to accomplish:\n\n"
                + task_definition
                + "\n\n"
                + "Here are the particular inputs to the task today:\n\n"
                + starting_variables
                + "\n\n"
            )
        )

    @override
    def make_prompt(
        self,
        *,
        previous_response: AIResponse | None = None,
        new_messages: list[ConversationAIMessage] | None = None,
        previous_messages_id: str | None = None,
    ) -> AIPrompt:
        """Make the prompt for the AI interface.

        Args:
            previous_response: The previous response. If `None`, the AI
                interface should make a new prompt from scratch.
            new_messages: The new messages to include in the prompt. If
                `previous_messages_id` is not provided, the AI interface should
                append the new messages to the previous prompt.
            previous_messages_id: The ID of the last response. If provided, the
                AI interface should not use the history of the messages, but
                only focus on the new messages.

        Returns:
            The prompt that will be sent to the [`BaseAIModel`
                ][conatus.models.ai_models.base.BaseAIModel].
        """
        system_message = self.make_system_message()
        return AIPrompt(
            system=system_message,
            previous_messages=(
                previous_response.conversation_history
                if previous_response is not None
                else []
            ),
            new_messages=(list(new_messages) if new_messages else []),
            previous_messages_id=previous_messages_id,
            tools=self.get_tool_specifications(),
        )

    def run_until_done(
        self, max_turns: int | None = None
    ) -> AIInterfaceRunResult:
        """Run the AI interface until it is done.

        This is a blocking call.

        Returns:
            The result of the run.
        """
        return run_async(self.arun_until_done(max_turns))

    async def arun_until_done(
        self, max_turns: int | None = None
    ) -> AIInterfaceRunResult:
        """Run the AI interface until it is done.

        Args:
            max_turns: The maximum number of turns to run the AI interface.
                If `None`, the AI interface will rely on the `max_turns`
                parameter in the task configuration.

        Returns:
            The state of the runtime and a boolean indicating whether the
            runtime was terminated.
        """
        cost: float = 0.0
        new_messages: list[ConversationAIMessage] = []
        previous_messages_id: str | None = None
        max_turns = max_turns or self.task_config.max_turns
        finish_reason: AIInterfaceRunFinishReason = "terminated"
        i = 0
        while not self.runtime.is_terminated:
            logger.info("Turn %d", i)
            ai_response = await self.arun(
                previous_response=self.latest_response,
                new_messages=new_messages or None,
                previous_messages_id=previous_messages_id,
            )
            if ai_response.cost != -1:
                cost += ai_response.cost
            _, responses = self.runtime.run(
                ai_response.code_snippets,
                ai_response.tool_calls,
            )
            new_messages = [*responses]
            previous_messages_id = ai_response.uid
            i += 1
            if i >= max_turns:
                finish_reason = "max_turns"
                break
        return AIInterfaceRunResult(
            state=self.runtime.state, cost=cost, finish_reason=finish_reason
        )

    @override
    def extract_result(
        self,
        *,
        latest_response: AIResponse,
        latest_prompt: AIPrompt,
        cost: float,
        finish_reason: AIInterfaceRunFinishReason,
    ) -> None:
        """Extract the result from the latest response.

        Args:
            latest_response: The latest response.
            latest_prompt: The latest prompt.
            cost: The cost of the latest response.
            finish_reason: The reason the latest response finished.
        """
