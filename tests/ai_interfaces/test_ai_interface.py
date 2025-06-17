"""Tests the BaseAIInterface class."""

import os
import sys
from collections.abc import Collection
from dataclasses import dataclass

from conatus import AIPrompt
from conatus.agents.ai_interfaces.base import (
    DEFAULT_MAX_TURNS,
    BaseAIInterface,
)
from conatus.models.inputs_outputs.messages import (
    ConversationAIMessage,
    SystemAIMessage,
)
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.names import ModelType
from conatus.models.open_ai.open_ai import OpenAIModel

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


def test_custom_simple_ai_interface() -> None:
    os.environ["ALWAYS_USE_MOCK"] = "true"

    sys_msg = "Try to predict the price of the stock in six months."

    @dataclass
    class StockPrediction:
        name: str
        six_month_price_prediction: float

    class StockPredictionAIInterface(BaseAIInterface[list[StockPrediction]]):
        interface_name: str = "stock_prediction_interface"
        model_type: ModelType | None = "chat"

        @override
        def make_prompt(
            self,
            *,
            conversation_history: Collection[ConversationAIMessage] = (),
            conversation_history_id: str | None = None,
            conversation_history_system_message: SystemAIMessage | None = None,
            previous_response: AIResponse[list[StockPrediction]]
            | AIResponse
            | None = None,
            new_messages: list[ConversationAIMessage] | None = None,
        ) -> AIPrompt[list[StockPrediction]]:
            system_message = sys_msg
            user_prompt = (
                "Here are a few stocks:\n"
                "* Apple: $100\n"
                "* Google: $200\n"
                "* Microsoft: $300\n"
                "What is the price of the stock in six months?"
            )
            return AIPrompt(
                system=system_message,
                user=user_prompt,
                output_schema=list[StockPrediction],
            )

    interface = StockPredictionAIInterface()
    assert interface.interface_name == "stock_prediction_interface"
    assert interface.model_type == "chat"
    assert (
        f"openai:{interface.model.model_config.model_name}"
        == OpenAIModel.default_model_name("chat")
    )
    assert interface.max_turns == DEFAULT_MAX_TURNS
    assert interface.cost == 0
    assert interface.stream is True

    payload = interface.run()
    # Yes, it's not actually a list of StockPrediction, but a string
    assert isinstance(payload.result, str)
    assert payload.response.prompt.system_message == SystemAIMessage(
        content=sys_msg
    )
