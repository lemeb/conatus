"""Prices for the models."""

from __future__ import annotations

import sys
from abc import abstractmethod
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Protocol, runtime_checkable

from conatus.models.names import ModelName, unclean_model_names_to_model_name

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        override,
    )

if TYPE_CHECKING:
    from conatus.models.inputs_outputs.usage import CompletionUsage


@runtime_checkable
class PricingStrategy(Protocol):
    """Defines the interface for pricing strategies."""

    @abstractmethod
    def cost(self, usage: CompletionUsage) -> float:  # pyright: ignore[reportInvalidAbstractMethod]
        """Compute the price of a single CompletionUsage.

        Args:
            usage: The usage record to evaluate.

        Returns:
            Price in USD. Returns -1 when the model is unknown or
                `usage.usage_was_never_given` is True.
        """


################################################################################
# PRICING STRATEGIES
################################################################################


@dataclass(slots=True, frozen=True)
class FlatPrice(PricingStrategy):
    """Flat price (same $/token regardless of volume or cache status)."""

    prompt_per_m: float
    """Price for every million prompt tokens."""

    completion_per_m: float
    """Price for every million completion tokens."""

    @override
    def cost(self, usage: CompletionUsage) -> float:
        """Compute cost using a flat rate per token.

        Args:
            usage: The usage record to evaluate.

        Returns:
            Total cost in USD, or -1 if usage was never given.
        """
        return (
            self.prompt_per_m * usage.prompt_tokens / 1_000_000
            + self.completion_per_m * usage.completion_tokens / 1_000_000
        )


@dataclass(slots=True, frozen=True)
class CachedAwarePrice(PricingStrategy):
    """Flat price plus a single cache price for reads and writes."""

    prompt_per_m: float
    """Price for every million prompt tokens."""

    completion_per_m: float
    """Price for every million completion tokens."""

    cached_per_m: float = 0.0
    """Price for every million cached tokens."""

    @override
    def cost(self, usage: CompletionUsage) -> float:
        """Compute cost including cache usage.

        Args:
            usage: The usage record to evaluate.

        Returns:
            Total cost in USD, or -1 if usage was never given.
        """
        cached_tokens = (usage.cached_used_tokens or 0) + (
            usage.cached_created_tokens or 0
        )
        # `prompt_tokens` is the *total* input; cached tokens are a subset of
        # it. Cached tokens are billed at the (discounted) cache rate *instead
        # of* the full prompt rate -- not in addition to it.
        non_cached_prompt_tokens = max(usage.prompt_tokens - cached_tokens, 0)
        return (
            self.prompt_per_m * non_cached_prompt_tokens / 1_000_000
            + self.completion_per_m * usage.completion_tokens / 1_000_000
            + self.cached_per_m * cached_tokens / 1_000_000
        )


@dataclass(slots=True, frozen=True)
class MultiCachedPrice(PricingStrategy):
    """Flat price plus separate prices for cache reads and writes."""

    prompt_per_m: float
    """Price for every million prompt tokens."""

    completion_per_m: float
    """Price for every million completion tokens."""

    cache_read_per_m: float
    """Price for every million read cached tokens."""

    cache_write_per_m: float
    """Price for every million write cached tokens."""

    @override
    def cost(self, usage: CompletionUsage) -> float:
        """Compute cost including separate cache read/write pricing.

        Args:
            usage: The usage record to evaluate.

        Returns:
            Total cost in USD, or -1 if usage was never given.
        """
        read = usage.cached_used_tokens or 0
        write = usage.cached_created_tokens or 0
        return (
            self.prompt_per_m * usage.prompt_tokens / 1_000_000
            + self.completion_per_m * usage.completion_tokens / 1_000_000
            + self.cache_read_per_m * read / 1_000_000
            + self.cache_write_per_m * write / 1_000_000
        )


@dataclass(slots=True, frozen=True)
class Tier:
    """One tier of a [`TieredPrice`][conatus.models.prices.TieredPrice]."""

    up_to_tokens: int | None
    """Upper exclusive bound for which the tier is valid.

    `None` means infinity.
    """

    prompt_price_per_m: float
    """Price for every million prompt tokens."""

    completion_price_per_m: float
    """Price for every million completion tokens."""


@dataclass(slots=True, frozen=True)
class TieredPrice(PricingStrategy):
    """Pricing strategy where rates change after token thresholds."""

    tiers: tuple[Tier, ...]
    """Ordered tuple of [`Tier`][conatus.models.prices.Tier] from lowest threshold to highest.

    The last tier should usually have `up_to_tokens=None`.
    """  # noqa: E501

    @override
    def cost(self, usage: CompletionUsage) -> float:
        """Compute cost across multiple tiers.

        Args:
            usage: The usage record to evaluate.

        Returns:
            Total cost in USD, or -1 if usage was never given.
        """
        prompt_tokens_is_zero = usage.prompt_tokens == 0
        completion_tokens_is_zero = usage.completion_tokens == 0
        if usage.usage_was_never_given and (
            prompt_tokens_is_zero and completion_tokens_is_zero
        ):
            return -1.0

        prompt_left: float = usage.prompt_tokens
        completion_left: float = usage.completion_tokens
        total_cost = 0.0

        for tier in self.tiers:
            if prompt_left == 0 and completion_left == 0:
                break
            capacity = (
                tier.up_to_tokens
                if tier.up_to_tokens is not None
                else float("inf")
            )
            use_prompt = min(prompt_left, capacity)
            use_completion = min(completion_left, capacity)
            total_cost += (
                tier.prompt_price_per_m * use_prompt / 1_000_000
                + tier.completion_price_per_m * use_completion / 1_000_000
            )
            prompt_left -= use_prompt
            completion_left -= use_completion

        return total_cost


################################################################################
# REGISTRY
################################################################################


@dataclass(slots=True, frozen=True)
class _PricingRegistry:
    """Singleton storing clean-model-key → strategy mappings."""

    _registry: dict[str, PricingStrategy] = field(default_factory=dict)

    def register(
        self,
        model_key: ModelName,
        strategy: PricingStrategy,
        alternates: tuple[ModelName, ...] = (),
    ) -> None:
        """Register a new pricing strategy.

        Args:
            model_key: The clean model identifier (no provider prefix).
            strategy: The [`PricingStrategy`
                ][conatus.models.prices.PricingStrategy] responsible for
                that model.
            alternates: Other model keys that map to the same strategy.
        """
        self._registry[model_key] = strategy
        for alternate in alternates:
            self._registry[alternate] = strategy

    def strategy_for(self, model_key: str) -> PricingStrategy | None:
        """Fetch the strategy for a given model key.

        Args:
            model_key: Clean model identifier.

        Returns:
            The PricingStrategy, or None if the model is unknown.
        """
        return self._registry.get(model_key)


REGISTRY = _PricingRegistry()

################################################################################
# OPENAI PRICES
################################################################################

REGISTRY.register(
    model_key="openai:gpt-4o",
    strategy=CachedAwarePrice(
        prompt_per_m=2.50, completion_per_m=10.00, cached_per_m=1.25
    ),
)
REGISTRY.register(
    model_key="openai:gpt-4o-mini",
    strategy=CachedAwarePrice(
        prompt_per_m=0.15, completion_per_m=0.60, cached_per_m=0.075
    ),
)
REGISTRY.register(
    model_key="openai:gpt-4.5-preview",
    strategy=CachedAwarePrice(
        prompt_per_m=75.00, completion_per_m=150.00, cached_per_m=37.50
    ),
)
REGISTRY.register(
    model_key="openai:gpt-4.1",
    strategy=CachedAwarePrice(
        prompt_per_m=2.00, completion_per_m=8.00, cached_per_m=0.50
    ),
)
REGISTRY.register(
    model_key="openai:gpt-4.1-mini",
    strategy=CachedAwarePrice(
        prompt_per_m=0.040, completion_per_m=1.60, cached_per_m=0.010
    ),
)
REGISTRY.register(
    model_key="openai:gpt-4.1-nano",
    strategy=CachedAwarePrice(
        prompt_per_m=0.10, completion_per_m=0.40, cached_per_m=0.025
    ),
)
REGISTRY.register(
    model_key="openai:o1",
    strategy=CachedAwarePrice(
        prompt_per_m=15.00, completion_per_m=60.00, cached_per_m=7.50
    ),
)
REGISTRY.register(
    model_key="openai:o1-mini",
    strategy=CachedAwarePrice(
        prompt_per_m=1.10, completion_per_m=4.40, cached_per_m=0.55
    ),
)
REGISTRY.register(
    model_key="openai:o1-pro",
    strategy=CachedAwarePrice(
        prompt_per_m=150.00, completion_per_m=600.00, cached_per_m=0.0
    ),
)
REGISTRY.register(
    model_key="openai:o3",
    strategy=CachedAwarePrice(
        prompt_per_m=10.00, completion_per_m=40.00, cached_per_m=2.50
    ),
)
REGISTRY.register(
    model_key="openai:o3-mini",
    strategy=CachedAwarePrice(
        prompt_per_m=1.10, completion_per_m=4.40, cached_per_m=0.55
    ),
)
REGISTRY.register(
    model_key="openai:o4-mini",
    strategy=CachedAwarePrice(
        prompt_per_m=1.10, completion_per_m=4.40, cached_per_m=0.275
    ),
)
REGISTRY.register(
    model_key="openai:gpt-5.5",
    strategy=CachedAwarePrice(
        prompt_per_m=5.00, completion_per_m=30.00, cached_per_m=0.50
    ),
)
REGISTRY.register(
    model_key="openai:gpt-5.4-mini",
    strategy=CachedAwarePrice(
        prompt_per_m=0.75, completion_per_m=4.50, cached_per_m=0.075
    ),
)
REGISTRY.register(
    model_key="openai:gpt-5.4-nano",
    strategy=CachedAwarePrice(
        prompt_per_m=0.20, completion_per_m=1.25, cached_per_m=0.02
    ),
)
REGISTRY.register(
    model_key="openai:computer-use-preview",
    strategy=CachedAwarePrice(
        prompt_per_m=3.00, completion_per_m=12.00, cached_per_m=0.0
    ),
)


################################################################################
# GOOGLE PRICES
################################################################################

REGISTRY.register(
    model_key="google:gemini-2.0-flash-lite",
    strategy=FlatPrice(prompt_per_m=0.075, completion_per_m=0.30),
)
REGISTRY.register(
    model_key="google:gemini-2.0-flash",
    strategy=CachedAwarePrice(
        prompt_per_m=0.10, completion_per_m=0.40, cached_per_m=0.025
    ),
)
REGISTRY.register(
    model_key="google:gemini-2.5-pro-preview-03-25",
    strategy=TieredPrice(
        tiers=(
            Tier(
                up_to_tokens=200_000,
                prompt_price_per_m=1.25,
                completion_price_per_m=10.00,
            ),  # ≤ 200k
            Tier(
                up_to_tokens=None,
                prompt_price_per_m=2.50,
                completion_price_per_m=15.00,
            ),  # > 200k
        )
    ),
)

################################################################################
# ANTHROPIC PRICES
################################################################################

REGISTRY.register(
    model_key="anthropic:claude-3-7-sonnet-latest",
    alternates=("anthropic:claude-3-7-sonnet-20250219",),
    strategy=MultiCachedPrice(
        prompt_per_m=3.0,
        completion_per_m=15.0,
        cache_read_per_m=0.30,
        cache_write_per_m=3.75,
    ),
)
REGISTRY.register(
    model_key="anthropic:claude-3-5-haiku-latest",
    strategy=MultiCachedPrice(
        prompt_per_m=0.80,
        completion_per_m=4.0,
        cache_read_per_m=0.08,
        cache_write_per_m=1.0,
    ),
)
REGISTRY.register(
    model_key="anthropic:claude-3-5-sonnet-latest",
    alternates=("anthropic:claude-3-5-sonnet-20241022",),
    strategy=MultiCachedPrice(
        prompt_per_m=3.0,
        completion_per_m=15.0,
        cache_read_per_m=0.30,
        cache_write_per_m=3.75,
    ),
)


def calculate_cost(usage: CompletionUsage) -> float:
    """Compute the cost of a [`CompletionUsage`][conatus.models.inputs_outputs.usage.CompletionUsage].

    Drops the provider prefix, normalizes unclean names via
    [`unclean_model_names_to_model_name`][conatus.models.names.unclean_model_names_to_model_name],
    and delegates to the appropriate
    [`PricingStrategy`][conatus.models.prices.PricingStrategy].

    Args:
        usage: The [`CompletionUsage`
            ][conatus.models.inputs_outputs.usage.CompletionUsage]
            whose cost must be evaluated.

    Returns:
        Price in USD, or -1 when the model is unknown or usage was never
            reported.
    """  # noqa: E501
    if usage.model_name is None:
        return -1.0

    # Clean "unclean" names if possible
    if usage.model_name in unclean_model_names_to_model_name:
        model_key: str = unclean_model_names_to_model_name[usage.model_name]
    else:
        model_key = usage.model_name

    strategy = REGISTRY.strategy_for(model_key)
    if strategy is None:
        return -1.0
    cost = strategy.cost(usage)
    if cost < 0:
        return -1.0
    if cost == 0 and usage.usage_was_never_given:
        return -1.0
    return cost
