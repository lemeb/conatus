"""Integration tests for conatus.models.prices.calculate_cost."""

from __future__ import annotations

import math

import pytest

from conatus.models.inputs_outputs.usage import CompletionUsage
from conatus.models.prices import calculate_cost

###############################################################################
# Helper
###############################################################################


def _isclose(
    a: float, b: float, *, rel: float = 1e-9, abs_: float = 0.0
) -> bool:
    """Shorthand wrapper around math.isclose with sane defaults.

    Args:
        a: The first value to compare.
        b: The second value to compare.
        rel: The relative tolerance.
        abs_: The absolute tolerance.

    Returns:
        True if the values are close, False otherwise.
    """
    return math.isclose(a, b, rel_tol=rel, abs_tol=abs_)


###############################################################################
# Cached-aware price  (openai:gpt-4o etc.)
###############################################################################


def test_cached_aware_price() -> None:
    """
    Verify cost for models that use the CachedAwarePrice strategy
    (openai:gpt-4o in the default registry).
    """
    usage = CompletionUsage(
        model_name="gpt-4o",
        prompt_tokens=1_000,
        completion_tokens=2_000,
        cached_used_tokens=400,
        usage_was_never_given=False,
    )
    # Strategy parameters taken from REGISTRY in prices.py. 400 of the 1_000
    # input tokens were cache reads: billed at the (cheaper) cache rate
    # *instead of* the full prompt rate -- not on top of it. The other 600 are
    # billed at the full prompt rate.
    expected = (
        2.50 * (1_000 - 400) / 1_000_000  # non-cached prompt
        + 10.00 * 2_000 / 1_000_000  # completion
        + 1.25 * 400 / 1_000_000  # cached reads, discounted
    )
    assert _isclose(calculate_cost(usage), expected)


###############################################################################
# Flat price (google:gemini-2.0-flash-lite)
###############################################################################


def test_flat_price() -> None:
    """Cost for a pure FlatPrice strategy (Gemini Flash-Lite)."""
    usage = CompletionUsage(
        model_name="google:gemini-2.0-flash-lite",
        prompt_tokens=4_000,
        completion_tokens=6_000,
        usage_was_never_given=False,
    )
    expected = 0.075 * 4_000 / 1_000_000 + 0.30 * 6_000 / 1_000_000
    assert _isclose(calculate_cost(usage), expected)


###############################################################################
# Multi-cached price  (anthropic:claude-3-7-sonnet-latest)
###############################################################################


def test_multi_cached_price() -> None:
    """Cost for a MultiCachedPrice strategy (Anthropic Claude 3-7 Sonnet)."""
    usage = CompletionUsage(
        model_name="anthropic:claude-3-7-sonnet-latest",
        prompt_tokens=1_000,
        completion_tokens=2_000,
        cached_used_tokens=3_000,
        cached_created_tokens=4_000,
        usage_was_never_given=False,
    )
    expected = (
        3.00 * 1_000 / 1_000_000  # prompt
        + 15.00 * 2_000 / 1_000_000  # completion
        + 0.30 * 3_000 / 1_000_000  # cache read
        + 3.75 * 4_000 / 1_000_000  # cache write
    )
    assert _isclose(calculate_cost(usage), expected)


###############################################################################
# Tiered price  (google:gemini-2.5-pro-preview-03-25)
###############################################################################


@pytest.mark.parametrize(
    argnames=("prompt_tokens", "completion_tokens", "expected"),
    argvalues=[
        pytest.param(
            150_000,
            150_000,
            (1.25 * 150_000 / 1_000_000 + 10.00 * 150_000 / 1_000_000),
            id="below-first-tier-cutoff",
        ),
        pytest.param(
            350_000,
            350_000,
            (
                # First 200k tokens at lower tier
                1.25 * 200_000 / 1_000_000
                + 10.00 * 200_000 / 1_000_000
                # Remaining 150k tokens at higher tier
                + 2.50 * 150_000 / 1_000_000
                + 15.00 * 150_000 / 1_000_000
            ),
            id="crossing-tier-cutoff",
        ),
    ],
)
def test_tiered_price(
    prompt_tokens: int, completion_tokens: int, expected: float
) -> None:
    """Tiered pricing strategy should accumulate costs correctly across tiers.

    Args:
        prompt_tokens: The number of prompt tokens.
        completion_tokens: The number of completion tokens.
        expected: The expected cost.
    """
    usage = CompletionUsage(
        model_name="google:gemini-2.5-pro-preview-03-25",
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        usage_was_never_given=False,
    )
    assert _isclose(calculate_cost(usage), expected)


###############################################################################
# Usage with zero tokens
###############################################################################


def test_usage_with_zero_is_minus_one() -> None:
    """A usage with zero tokens is -1 if `usage_was_never_given` is True."""
    usage = CompletionUsage(
        model_name="google:gemini-2.5-pro-preview-03-25",
        prompt_tokens=0,
        completion_tokens=0,
    )
    assert calculate_cost(usage) == -1.0


def test_usage_has_minus_one_lower_bound() -> None:
    """A usage with zero tokens is -1 if `usage_was_never_given` is True."""
    usage = CompletionUsage(
        model_name="google:gemini-2.5-pro-preview-03-25",
        prompt_tokens=0,
        completion_tokens=0,
    )
    assert calculate_cost(usage) == -1.0
    usage2 = CompletionUsage(
        model_name="google:gemini-2.5-pro-preview-03-25",
        prompt_tokens=0,
        completion_tokens=0,
    )
    assert calculate_cost(usage2) == -1.0
    assert calculate_cost(usage + usage2) == -1.0


###############################################################################
# Never given usage
###############################################################################


def test_usage_was_never_given_returns_minus_one() -> None:
    """Even with a known model, a 'never given' usage must cost -1."""
    usage = CompletionUsage(
        model_name="openai:gpt-4o",
        prompt_tokens=0,
        completion_tokens=0,
        usage_was_never_given=True,
    )
    assert calculate_cost(usage) == -1.0

    usage = CompletionUsage(
        model_name="openai:gpt-4o",
        prompt_tokens=0,
        completion_tokens=0,
        usage_was_never_given=False,
    )
    assert calculate_cost(usage) == 0.0


def test_unknown_model_returns_minus_one() -> None:
    """An unregistered model name yields a -1 cost sentinel."""
    usage = CompletionUsage(
        model_name="some-vendor:totally-made-up-model",
        prompt_tokens=10,
        completion_tokens=10,
        usage_was_never_given=False,
    )
    assert calculate_cost(usage) == -1.0


def test_none_model_returns_minus_one() -> None:
    """A None model_name value yields a -1 cost sentinel."""
    usage = CompletionUsage(
        model_name=None,
        prompt_tokens=10,
        completion_tokens=10,
        usage_was_never_given=False,
    )
    assert calculate_cost(usage) == -1.0


###############################################################################
# Unclean model names mapping
###############################################################################


def test_unclean_model_name_mapping() -> None:
    """
    An 'unclean' model name (e.g. 'gpt-4o') should be normalized internally
    and still resolve to the correct strategy/cost.
    """
    # Same values used in the cached-aware test for an apple-to-apple check
    usage_unclean = CompletionUsage(
        model_name="gpt-4o",  # <-- no provider prefix on purpose
        prompt_tokens=1_000,
        completion_tokens=2_000,
        cached_used_tokens=500,
        cached_created_tokens=500,
        usage_was_never_given=False,
    )
    usage_clean = CompletionUsage(
        model_name="openai:gpt-4o",
        prompt_tokens=1_000,
        completion_tokens=2_000,
        cached_used_tokens=500,
        cached_created_tokens=500,
        usage_was_never_given=False,
    )
    assert _isclose(
        calculate_cost(usage_unclean),
        calculate_cost(usage_clean),
    )
