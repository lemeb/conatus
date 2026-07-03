"""Test the task decorator."""
# Fine to import the private _types.ParamType
# ruff: noqa: PLC2701

from collections import OrderedDict
from typing import Any

import pytest

from conatus_actions.html_actions import html_find_all
from conatus_common._types import ParamType
from conatus_core.agents.base import MockAgent
from conatus_core.runtime.variable import RuntimeVariable
from conatus_core.tasks.callable_parsing.parse_outputs import (
    convert_to_output_form,
)
from conatus_core.tasks.decorator import task
from conatus_core.tasks.default import MockTask, StrictlyTypedTask, Task


def test_task_decorator() -> None:
    @task
    def simple_task() -> None:
        pass  # pragma: no cover

    assert simple_task.description == ""
    assert simple_task.definition.name == "simple_task"


def test_a_tad_more_complex_task() -> None:
    @task
    def complex_task(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        pass  # pragma: no cover

    assert complex_task.description == ""
    assert complex_task.definition.name == "complex_task"
    assert complex_task.inputs == OrderedDict({"a": int, "b": str})
    assert complex_task.outputs == OrderedDict(
        {"output_int_0": int, "output_str_0": str}
    )


def test_task_decorator_with_docstring() -> None:
    @task
    def complex_task(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        """This is a complex task."""

    assert complex_task.description == "This is a complex task."
    assert complex_task.definition.name == "complex_task"
    assert type(complex_task) is Task


def test_task_decorator_with_docstring_and_parentheses() -> None:
    @task()
    def complex_task(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        """This is a complex task."""

    assert complex_task.description == "This is a complex task."
    assert complex_task.definition.name == "complex_task"
    assert type(complex_task) is Task


def test_task_decorator_with_arguments() -> None:
    @task(actions=[html_find_all])
    def complex_task(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        """This is a complex task."""
        # pragma: no cover

    assert complex_task.description == "This is a complex task."
    assert complex_task.definition.user_provided_actions_keys == [
        "html_find_all"
    ]
    assert type(complex_task) is Task


def test_task_decorator_with_extend() -> None:
    @task(using=StrictlyTypedTask)
    def complex_task(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        """This is a complex task."""
        # pragma: no cover

    assert type(complex_task) is StrictlyTypedTask


def test_cls_specific_decorator() -> None:
    @StrictlyTypedTask.from_function
    def complex_task2(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        """This is a complex task."""
        # pragma: no cover

    assert type(complex_task2) is StrictlyTypedTask


def test_cls_specific_decorator_with_parentheses() -> None:
    @StrictlyTypedTask.from_function()
    def complex_task2(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        """This is a complex task."""
        # pragma: no cover

    assert type(complex_task2) is StrictlyTypedTask


def test_task_decorator_with_none_outputs() -> None:
    @Task
    def task_with_none_outputs() -> None:
        pass  # pragma: no cover

    assert task_with_none_outputs.outputs == {}
    assert (
        convert_to_output_form(
            task_with_none_outputs.definition,
            {
                "success": RuntimeVariable(
                    name="success", value=True, imported=True
                )
            },
        )
        is None
    )


def test_task_decorator_with_any_outputs() -> None:
    @Task
    def task_with_any_outputs():  # type: ignore[no-untyped-def] # noqa: ANN202
        pass  # pragma: no cover

    value = "10"
    assert task_with_any_outputs.outputs == {"result": Any}
    assert (
        convert_to_output_form(
            task_with_any_outputs.definition,
            {
                "result": RuntimeVariable(
                    name="result", value=value, imported=True
                )
            },
        )
        is value
    )


def test_task_decorator_with_outputs_fails_with_wrong_return_value() -> None:
    @Task
    def task_with_outputs() -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType]
        pass  # pragma: no cover

    with pytest.raises(
        ValueError,
        match=(
            r"The output 'output_str_0' is expected by the task, "
            r"but it is not present in the results."
        ),
    ):
        _ = convert_to_output_form(
            task_with_outputs.definition,
            {
                "output_int_0": RuntimeVariable(
                    name="output_int_0",
                    value=1,
                    imported=True,
                ),
            },
        )


def test_task_decorator_correct_handles_generic() -> None:
    @MockTask
    def mock_task(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        pass  # pragma: no cover

    assert type(mock_task) is MockTask


def test_task_decorator_with_args_correct_handles_generic() -> None:
    @MockTask(actions=[html_find_all])
    def mock_task(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        pass  # pragma: no cover

    assert type(mock_task) is MockTask


def test_task_decorator_with_paren_correct_handles_generic() -> None:
    @MockTask()
    def mock_task(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        pass  # pragma: no cover

    assert type(mock_task) is MockTask
    assert type(mock_task.agent) is MockAgent  # pyright: ignore[reportUnknownMemberType, reportUnknownArgumentType]


class MockAgent2(MockAgent[ParamType, ...]):
    pass


def test_task_decorator_manual_correct_handles_generic() -> None:
    def mock_task(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        pass  # pragma: no cover

    mock_task_task = MockTask(mock_task)
    assert type(mock_task_task) is MockTask

    mock_task_task = MockTask(mock_task, agent_cls=MockAgent2)  # type: ignore[arg-type]
    assert type(mock_task_task) is MockTask
    assert type(mock_task_task.agent) is MockAgent2


def test_default_task_decorator_manual_correct_handles_generic() -> None:
    def mock_task(a: int, b: str) -> tuple[int, str]:  # type: ignore[empty-body] # pyright: ignore[reportReturnType, reportUnusedParameter]
        pass  # pragma: no cover

    mock_task_task = Task(mock_task, agent_cls=MockAgent2)
    assert type(mock_task_task) is Task
    assert type(mock_task_task.agent) is MockAgent2
