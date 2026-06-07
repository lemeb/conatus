"""AI interfaces for very simple interactions."""

import sys
from collections.abc import Collection, Sequence

from conatus.actions.action import Action
from conatus.actions.raw_action import RawAction
from conatus.actions.starter_packs import ActionStarterPack
from conatus.agents.ai_interfaces.base import BaseAIInterface, Result
from conatus.models.config import ModelConfig, ModelConfigTD
from conatus.models.inputs_outputs.messages import (
    ConversationAIMessage,
    SystemAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.names import ModelType
from conatus.tasks.config import ConsolidatedTaskConfig
from conatus_common._types import ParamType
from conatus_common.io.file import FileWriter

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


class PlainAIInterface(BaseAIInterface[Result]):
    """An AI interface designed for very simple interactions.

    The main distinction of this AI interface is that all it takes is a
    `user_prompt` and optionally a `system_prompt`. You can also pass an
    `output_schema`, which will be used to validate the output of the AI
    interface.

    ```python
    from dataclasses import dataclass
    from conatus.agents.ai_interfaces.plain import PlainAIInterface

    @dataclass
    class Macros:
        calories: int
        protein: float
        carbs: float
        fat: float

    food_items = ["slice of pizza", "pot of yogurt", "ounce of cheese"]
    for item in food_items:
        ai_interface = PlainAIInterface(
            user_prompt=f"What are (roughly) the macros for {item}?",
            output_schema=Macros,
            model_type="reasoning",
        )
        payload = ai_interface.run()
        print(f"{item}: {payload.result}")
    # > slice of pizza: Macros(calories=285, protein=12.0, carbs=36.0, fat=10.0)
    # > pot of yogurt: Macros(calories=100, protein=6.0, carbs=12.0, fat=2.0)
    # > ounce of cheese: Macros(calories=110, protein=7.0, carbs=1.0, fat=9.0)
    ```
    """

    interface_name: str = "plain"

    user_prompt: str
    """The user prompt for the AI interface."""

    system_prompt: str | None = None
    """The system prompt for the AI interface."""

    output_schema: type[Result] | None = None
    """The output schema for the AI interface."""

    def __init__(  # noqa: PLR0913
        self,
        *,
        user_prompt: str,
        system_prompt: str | None = None,
        output_schema: type[Result] | None = None,
        task_config: ConsolidatedTaskConfig | None = None,
        run_writer: FileWriter | None = None,
        model_config: ModelConfig | ModelConfigTD | None = None,
        model_type: ModelType | None = None,
        interface_name: str | None = None,
        max_turns: int | None = None,
        actions: Collection[Action]
        | Sequence[RawAction]
        | ActionStarterPack
        | None = None,
        stop_if_no_tool_calls: bool = True,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI interface.

        Args:
            user_prompt: The user prompt for the AI interface.
            system_prompt: The system prompt for the AI interface.
            output_schema: The output schema for the AI interface.
            task_config: The task configuration for the AI interface.
            run_writer: The writer used to log run information.
            model_config: The configuration for the model.
            model_type: The type of model to use for the AI interface. If
                `None`, we will attempt to retrieve it from a class attribute.
            interface_name: The name of the AI interface. Will otherwise be
                the snake case of the class name.
            actions: The actions to use for the AI interface.
            max_turns: The maximum number of turns the AI interface can take.
                Defaults to 1, but can be overridden by the subclass or the
                user in the constructor.
            stop_if_no_tool_calls: Whether to stop the run if no tool calls are
                made. Defaults to `True`.
            kwargs: Additional parameters for the AI interface.
        """
        super().__init__(
            task_config=task_config,
            run_writer=run_writer,
            model_config=model_config,
            model_type=model_type,
            interface_name=interface_name,
            max_turns=max_turns,
            runtime=None,
            actions=actions,
            computer_use_mode=None,
            only_keep_one_computer_use_environment=None,
            stop_if_no_tool_calls=stop_if_no_tool_calls,
            hide_runtime_from_ai=True,
            **kwargs,
        )
        self.user_prompt = user_prompt
        self.system_prompt = system_prompt
        self.output_schema = output_schema

    @override
    def make_first_prompt(
        self,
        *,
        conversation_history: Collection[ConversationAIMessage] = (),
        conversation_history_id: str | None = None,
        conversation_history_system_message: SystemAIMessage | None = None,
    ) -> AIPrompt | AIPrompt[Result]:
        return AIPrompt(
            system=self.system_prompt,
            user=self.user_prompt,
            output_schema=self.output_schema,
            tools=self.get_tool_specifications(),
        )

    @override
    def make_new_prompt(
        self,
        *,
        conversation_history: Collection[ConversationAIMessage] = (),
        conversation_history_id: str | None = None,
        conversation_history_system_message: SystemAIMessage | None = None,
        previous_response: AIResponse[Result] | AIResponse | None = None,
        new_messages: list[ConversationAIMessage] | None = None,
    ) -> AIPrompt | AIPrompt[Result]:
        return AIPrompt(
            system=self.system_prompt,
            previous_messages=conversation_history,
            new_messages=new_messages or [],
            output_schema=self.output_schema,
            tools=self.get_tool_specifications(),
            previous_messages_id=conversation_history_id,
        )
