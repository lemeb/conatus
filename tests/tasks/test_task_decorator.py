"""Test the task decorator."""

from collections import OrderedDict

from conatus.actions.preloaded.html_actions import html_find_all
from conatus.tasks.decorator import task
from conatus.tasks.default import StrictlyTypedTask, Task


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
