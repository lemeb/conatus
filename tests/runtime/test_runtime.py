"""Various tests for the Runtime class."""

from typing import TYPE_CHECKING, cast

import pytest

from conatus import action
from conatus.actions.preloaded.html_actions import (
    get_attributes_from_list,
    html_find_all,
)
from conatus.actions.preloaded.html_helpers import HTML
from conatus.runtime.runtime import Runtime
from conatus.tasks.config import ConsolidatedTaskConfig, TaskConfig
from conatus.tasks.default import Task
from conatus.utils.callable_parsing.runtime import generate_state_and_runtime
from tests.utils import fixtures_folder

if TYPE_CHECKING:
    from conatus._types import ParamType
    from conatus.tasks.base import BaseTask

################################################################################
# FIXTURES
################################################################################


@pytest.fixture
def html_document() -> HTML:
    """Return an HTML document."""
    return HTML.from_file(str(fixtures_folder / "le_monde.html"))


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


@action
def echo_with_none_args(text_or_none: str | None, text: str = "hola") -> str:
    """Echo the text.

    Args:
        text: The text to echo.

    Returns:
        The text.
    """
    return f"{text} {text_or_none}"


def test_echo_with_none_args() -> None:
    """Test the echo action."""
    assert echo_with_none_args("Hello, world!") == "hola Hello, world!"
    assert echo_with_none_args(None) == "hola None"


def test_runtime_actions_property(sample_runtime: Runtime) -> None:
    assert sample_runtime.actions == [echo]


################################################################################
# CONFIGURATION TESTS
################################################################################


def test_runtime_can_be_instantiated_with_task_config() -> None:
    task_config = TaskConfig({"preferred_model": "openai:gpt-4o"})
    runtime = Runtime(config=task_config, actions=[])
    assert runtime.config == ConsolidatedTaskConfig(
        user_provided_config=task_config
    )


################################################################################
# RUNTIME HIDE VARIABLES FROM AI TESTS
################################################################################


def test_runtime_hide_variables_from_ai_with_non_json_serializable_param() -> (
    None
):
    @action
    def non_json_serializable_param(param: object) -> None:  # pragma: no cover
        """An action with a non-JSON-serializable parameter."""
        _ = param  # Use the parameter to avoid linter warning

    # This should raise a ValueError because the action has a
    # non-JSON-serializable parameter
    with pytest.raises(ValueError, match="not JSON-serializable"):
        _ = Runtime(
            actions=[non_json_serializable_param], hide_variables_from_ai=True
        )


################################################################################
# RUNTIME COMPATIBILITY MATRIX TESTS
################################################################################


def test_remove_var_from_compat_matrix(html_document: HTML) -> None:
    """Test repr_at_step."""
    task: Task[HTML, []] = Task(
        "Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        name="test_remove_var_from_compat_matrix",
        starting_variables={"html_doc": html_document},
        outputs=HTML,
    )
    expected_compat_matrix: dict[str, set[str]] = {
        "get_attributes_from_list$attr": set(),
        "get_attributes_from_list$elements": set(),
        "html_find_all$attrs_pairs": set(),
        "html_find_all$class_": set(),
        "html_find_all$href": set(),
        "html_find_all$html": {"html_doc"},
        "html_find_all$id": set(),
        "html_find_all$tag": set(),
        "html_find_all$treat_as_regex": set(),
        "terminate$success": set(),
        "terminate$result": {"html_doc"},
    }
    _, runtime = generate_state_and_runtime(
        task=cast("BaseTask[ParamType, ...]", task)
    )
    assert runtime.compatible_variables_matrix == expected_compat_matrix
    # We modify the matrix on purpose
    runtime.compatible_variables_matrix["html_find_all$id"] = {"html_doc"}
    # But it doesn't matter, because it's removed from the matrix
    # after we run it through Runtime.compute_compatible_variables_matrix
    new_compat_matrix = runtime.compute_compatible_variables_matrix(
        runtime.state.variables,
        runtime.parameter_validation_model,
        from_existing=runtime.compatible_variables_matrix,
    )
    assert new_compat_matrix == expected_compat_matrix


################################################################################
# ACTION AVAILABILITY TESTS
################################################################################


def test_action_availability(html_document: HTML) -> None:
    runtime = Runtime(
        actions=[html_find_all, get_attributes_from_list],  # type: ignore[arg-type]
    )
    assert runtime.action_availability.__dict__ == {
        "always": [],
        "sometimes": ["html_find_all", "get_attributes_from_list"],
        "now": [],
        "not_now": ["html_find_all", "get_attributes_from_list"],
    }
    assert runtime.available_actions == []
    assert runtime.unavailable_actions == [
        html_find_all,
        get_attributes_from_list,
    ]
    _ = runtime.import_variable(value=html_document, name="html_doc")
    assert runtime.action_availability.__dict__ == {
        "always": [],
        "sometimes": ["html_find_all", "get_attributes_from_list"],
        "now": ["html_find_all"],
        "not_now": ["get_attributes_from_list"],
    }
    assert runtime.available_actions == [html_find_all]
    assert runtime.unavailable_actions == [get_attributes_from_list]
