"""Prices for the models."""

import sys

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )


class ModelPrice(TypedDict):
    """Price for a model."""

    prompt_1m: float
    """Price for every million prompt tokens."""

    completion_1m: float
    """Price for every million completion tokens."""


_prices_dict: dict[str, ModelPrice] = {
    "gpt-4o": {
        "prompt_1m": 2.5,
        "completion_1m": 10,
    },
    "gpt-4o-mini": {
        "prompt_1m": 0.15,
        "completion_1m": 0.6,
    },
    "gpt-4.5-preview": {
        "prompt_1m": 75,
        "completion_1m": 150,
    },
    "gpt-4": {
        "prompt_1m": 30,
        "completion_1m": 60,
    },
    "gpt-4-turbo": {
        "prompt_1m": 10,
        "completion_1m": 30,
    },
    "o1-mini": {
        "prompt_1m": 1.10,
        "completion_1m": 4.40,
    },
    "o1": {
        "prompt_1m": 15,
        "completion_1m": 60,
    },
    "o3-mini": {
        "prompt_1m": 1.10,
        "completion_1m": 4.40,
    },
    "gemini-2.5-pro-preview-03-25": {
        "prompt_1m": 1.25,
        "completion_1m": 10,
    },
}

prices_dict: dict[str, ModelPrice] = _prices_dict
"""Dictionary of model prices."""
