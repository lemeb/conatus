"""Tests for the runtime."""

import pytest

from conatus.actions import action
from conatus.runtime.runtime import Runtime
from conatus.tasks.config import TaskConfig


@action
def echo(text: str) -> str:
    """Echo the text.

    Args:
        text: The text to echo.

    Returns:
        The text.
    """
    return text


def test_echo_action() -> None:
    """Test the echo action."""
    assert echo("Hello, world!") == "Hello, world!"


@pytest.fixture
def sample_runtime() -> Runtime:
    return Runtime(
        actions=[echo],
        config=TaskConfig(),
    )


def test_runtime_actions_property(sample_runtime: Runtime) -> None:
    assert sample_runtime.actions == [echo]
