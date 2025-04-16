"""Data classes for the usage statistics."""
# Fine to override __add__ with the subtype
# pyright: reportIncompatibleMethodOverride=false

from __future__ import annotations

import sys
from dataclasses import dataclass

from conatus.models.inputs_outputs.common import Addable
from conatus.models.prices import prices_dict

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]


@dataclass(frozen=True)
class CompletionUsage(Addable):
    """Completion usage statistics.

    Note that you can add [`CompletionUsage`
    ][conatus.models.inputs_outputs.usage.CompletionUsage] instances together,
    which is useful for accumulating usage during streaming.

    Attributes:
        model_name: The model name of the completion usage.
        prompt_tokens: The prompt tokens of the completion usage.
        completion_tokens: The completion tokens of the completion usage.
        cached_used_tokens: The tokens that were resulting from a cache read.
        cached_created_tokens: The tokens that were resulted in a cache write.
            Only supported by Anthropic.
        total_tokens: The total tokens of the completion usage.
        extra_fields: Extra fields to store additional usage statistics.
            <br/> These fields need to be addable as well, and we assume that
            the default value is `0`.
        usage_was_never_given: Flag to indicate that the usage was never given.
            <br/> This is useful to indicate errors if the usage was not sent
            back by the AI provider.
        always_override_previous_usage: Flag to indicate that the previous
            usage should be overridden. In this case, addition will really
            mean that the previous usage is forgotten and the new usage is
            used instead.
    """

    model_name: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cached_used_tokens: int | None = None
    cached_created_tokens: int | None = None
    extra_fields: dict[str, int | None] | None = None
    usage_was_never_given: bool = True
    always_override_previous_usage: bool = False

    @override
    def __add__(self, other: Self | None) -> Self:
        """Add a `CompletionUsage` and a `CompletionUsage`.

        Note that neither `self` nor `other` are modified.

        Args:
            other: The instance of `CompletionUsage`.

        Returns:
            (CompletionUsage): The instance of `CompletionUsage`
                that is the sum of the two.
        """
        if other is None:
            return self

        if self.always_override_previous_usage:
            return other

        prompt_tokens = self.prompt_tokens + other.prompt_tokens
        completion_tokens = self.completion_tokens + other.completion_tokens
        total_tokens = self.total_tokens + other.total_tokens
        usage_was_never_given = (
            self.usage_was_never_given or other.usage_was_never_given
        )

        if self.extra_fields is None and other.extra_fields is None:
            extra_fields = None
        else:
            extra_fields = (
                self.extra_fields.copy()
                if self.extra_fields is not None
                else {}
            )
            if other.extra_fields is not None:
                for field, rhs_value in other.extra_fields.items():
                    lhs_value = extra_fields.get(field, None)
                    match (lhs_value, rhs_value):
                        case (None, None):
                            pass
                        case (None, int()):
                            extra_fields[field] = rhs_value
                        case (int(), None):
                            extra_fields[field] = lhs_value
                        case (int(), int()):
                            extra_fields[field] = lhs_value + rhs_value

        return type(self)(
            model_name=self.model_name,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            extra_fields=extra_fields,
            usage_was_never_given=usage_was_never_given,
        )

    @property
    def cost(self) -> float:
        """Get the price of the completion usage."""
        if self.model_name is None:
            return -1
        if self.model_name not in prices_dict:
            return -1
        prices = prices_dict[self.model_name]
        return (
            prices["prompt_1m"] * self.prompt_tokens / 1_000_000
            + prices["completion_1m"] * self.completion_tokens / 1_000_000
        )

    @override
    def __hash__(self) -> int:
        """Hash a completion usage.

        Returns:
            The hash of the completion usage.
        """
        h = 0
        h ^= hash(self.model_name)
        h ^= hash(self.prompt_tokens)
        h ^= hash(self.completion_tokens)
        h ^= hash(self.total_tokens)
        if self.extra_fields is not None:  # pragma: no branch
            for field, value in self.extra_fields.items():
                h ^= hash(field)
                h ^= hash(value)
        h ^= hash(self.usage_was_never_given)
        return h
