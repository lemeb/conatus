"""Tests for the warnings emitted while processing user-provided actions."""

import logging

import pytest

from conatus import action
from conatus.utils.callable_parsing.actions import (
    process_user_provided_actions,
)


def test_multi_action_warnings_are_newline_separated(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Each non-retrievable action's warning block must start on its own line.

    Two non-retrievable actions used to have their warning blocks concatenated
    with no separator, so the second action's bullet ran onto the end of the
    first block ("...outside of that function.- second_action ...").
    """

    @action
    def offending_one(  # pragma: no cover
        x: int,  # pyright: ignore[reportUnusedParameter]
    ) -> None:
        pass

    @action
    def offending_two(  # pragma: no cover
        y: int,  # pyright: ignore[reportUnusedParameter]
    ) -> None:
        pass

    with caplog.at_level(logging.WARNING, logger="conatus"):
        _ = process_user_provided_actions(
            [offending_one, offending_two],
            accepts_empty_actions_parameter=False,
        )

    warning = "\n".join(record.message for record in caplog.records)
    assert "offending_one" in warning
    assert "offending_two" in warning
    # The run-on signature: a block ends with "function." and the next bullet
    # follows immediately. The fix inserts a newline between blocks.
    assert "function.- " not in warning
    assert "function.\n- " in warning


def test_single_action_warning_is_unchanged(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A single non-retrievable action still produces exactly one bullet."""

    @action
    def offending_solo(  # pragma: no cover
        x: int,  # pyright: ignore[reportUnusedParameter]
    ) -> None:
        pass

    with caplog.at_level(logging.WARNING, logger="conatus"):
        _ = process_user_provided_actions(
            [offending_solo],
            accepts_empty_actions_parameter=False,
        )

    warning = "\n".join(record.message for record in caplog.records)
    assert warning.count("in your list)") == 1
