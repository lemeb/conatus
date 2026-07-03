"""Various tests for the Runtime class."""

import logging
from typing import TYPE_CHECKING, cast

import pytest

from conatus import action
from conatus_actions.html_actions import (
    get_attributes_from_list,
    html_find_all,
)
from conatus_actions.html_helpers import HTML
from conatus_core.runtime.runtime import Runtime
from conatus_core.tasks.callable_parsing.runtime import (
    generate_state_and_runtime,
)
from conatus_core.tasks.config import ConsolidatedTaskConfig, TaskConfig
from conatus_core.tasks.default import Task
from tests.utils import fixtures_folder

if TYPE_CHECKING:
    from conatus_common._types import ParamType
    from conatus_core.tasks.base import BaseTask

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


def test_runtime_hide_from_ai_with_non_json_serializable_param() -> None:
    @action
    def non_json_serializable_param(param: object) -> None:  # pragma: no cover
        """An action with a non-JSON-serializable parameter."""
        _ = param  # Use the parameter to avoid linter warning

    # This should raise a ValueError because the action has a
    # non-JSON-serializable parameter
    with pytest.raises(ValueError, match="not JSON-serializable"):
        _ = Runtime(actions=[non_json_serializable_param], hide_from_ai=True)


def test_get_action_json_schemas_skips_non_serializable_when_hiding(
    html_document: HTML,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Hiding variables post-construction skips non-serializable actions loudly.

    Agents such as [`ReactAgent`][conatus_core.agents.react.ReactAgent] build a
    runtime with variables visible and then flip `hide_from_ai` to `True`
    afterwards, bypassing the
    constructor-time validation. In that case, an action with a
    non-JSON-serializable parameter (e.g. `html_find_all`, which takes an
    `HTML`) cannot be offered to the model by reference, so it must be skipped
    rather than crashing the whole run -- but the drop is logged (once per
    action) rather than swallowed silently.
    """
    runtime = Runtime(
        actions=[html_find_all, get_attributes_from_list],  # type: ignore[arg-type]
    )
    # Import a compatible variable so `html_find_all` is actually *available*
    # (its `html` parameter has a matching variable); otherwise it would be
    # dropped for being unavailable and never reach the skip path.
    _ = runtime.import_variable(value=html_document, name="html_doc")
    # Flip the flag the way an AI interface does, post-construction.
    runtime.hide_from_ai = True

    # The call must not raise, and the non-serializable action is dropped.
    with caplog.at_level(logging.WARNING, logger="conatus"):
        schemas = runtime.get_action_json_schemas()
    assert "html_find_all" not in schemas

    # The drop is loud: the skipped action is named in a warning.
    assert "html_find_all" in caplog.text
    assert "hide_from_ai" in caplog.text

    # ... but only once per action, even across repeated turns.
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="conatus"):
        _ = runtime.get_action_json_schemas()
    assert "html_find_all" not in caplog.text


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
