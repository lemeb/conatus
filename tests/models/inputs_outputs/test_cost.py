"""Test the cost of the inputs and outputs."""

from conatus.models.inputs_outputs.usage import CompletionUsage
from tests.fixtures.mock_messages.common import (
    ai_response_xxl,
)

###############################################################################
# COST CALCULATION
###############################################################################


def test_ai_response_cost() -> None:
    assert ai_response_xxl.cost == -1


def test_completion_cost() -> None:
    completion_usage = CompletionUsage(
        model_name="gpt-4o",
        prompt_tokens=101,
        completion_tokens=102,
        total_tokens=203,
    )
    assert completion_usage.cost == (
        (2.5 * 101) / 1_000_000 + (10.0 * 102) / 1_000_000
    )


def test_completion_cost_with_model_name_not_in_prices_dict() -> None:
    completion_usage = CompletionUsage(
        model_name="gpt-6o-mini",
        prompt_tokens=101,
        completion_tokens=102,
        total_tokens=203,
    )
    assert completion_usage.cost == -1


def test_completion_cost_with_model_none() -> None:
    completion_usage = CompletionUsage(
        model_name=None,
        prompt_tokens=101,
        completion_tokens=102,
        total_tokens=203,
    )
    assert completion_usage.cost == -1
