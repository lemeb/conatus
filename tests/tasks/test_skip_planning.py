"""Tests for the skip_planning task-config knob on the default Agent."""

import os
from typing import TYPE_CHECKING, cast, final

import pytest

from conatus import action
from conatus_core.tasks.callable_parsing.runtime import (
    generate_state_and_runtime,
)
from conatus_core.tasks.default import Task

if TYPE_CHECKING:
    from conatus_common._types import ParamType
    from conatus_core.runtime.runtime import Runtime
    from conatus_core.runtime.state import RuntimeState

_ = os.environ.setdefault("OPENAI_API_KEY", "fake")


@action
def noop() -> None:
    """Do nothing of consequence."""
    return  # pragma: no cover


@final
class _FakePayload:
    """Stand-in for an AI-interface run payload."""

    def __init__(
        self, *, state: "RuntimeState | None", result: str | None = None
    ) -> None:
        self.cost = -1  # so the agent skips real cost accounting
        self.result = result
        self.state = state


def _make_task(*, skip_planning: bool) -> Task[None, []]:
    # No outputs: the run completes without requiring a `result` variable.
    return Task[None, []](
        description="desc",
        name="t",
        actions=[noop],
        config={"skip_planning": skip_planning},
    )


@final
class _FakePlanning:
    instances = 0

    def __init__(self, **_kwargs: object) -> None:
        type(self).instances += 1

    def run(self) -> _FakePayload:
        return _FakePayload(state=None, result="PLAN")


@final
class _FakeExecution:
    last_instructions: str | None = "UNSET"

    def __init__(
        self,
        *,
        runtime: "Runtime",
        instructions: str | None,
        **_kwargs: object,
    ) -> None:
        type(self).last_instructions = instructions
        self._state = runtime.state

    def run(self) -> _FakePayload:
        return _FakePayload(state=self._state)


def _patch(monkeypatch: pytest.MonkeyPatch) -> None:
    _FakePlanning.instances = 0
    _FakeExecution.last_instructions = "UNSET"
    monkeypatch.setattr(
        "conatus_core.agents.base.PlanningAIInterface", _FakePlanning
    )
    monkeypatch.setattr(
        "conatus_core.agents.base.ExecutionAIInterface", _FakeExecution
    )


def test_skip_planning_bypasses_planning_interface(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch(monkeypatch)
    task = _make_task(skip_planning=True)
    _state, runtime = generate_state_and_runtime(
        task=cast("Task[ParamType, ...]", task)
    )
    _ = task.agent.run(runtime, None)

    assert _FakePlanning.instances == 0
    assert _FakeExecution.last_instructions is None


def test_planning_runs_and_feeds_execution_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _patch(monkeypatch)
    task = _make_task(skip_planning=False)
    _state, runtime = generate_state_and_runtime(
        task=cast("Task[ParamType, ...]", task)
    )
    _ = task.agent.run(runtime, None)

    assert _FakePlanning.instances == 1
    assert _FakeExecution.last_instructions == "PLAN"
