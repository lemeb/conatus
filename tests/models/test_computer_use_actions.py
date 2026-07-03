"""Tests for computer use actions."""

import pytest

from conatus_core.runtime.variable import RuntimeVariable
from conatus_llm.inputs_outputs.tool_calls import (
    CUBackClick,
    CUCursorPosition,
    CUDrag,
    CUForwardClick,
    CUKeypress,
    CUKeypressHold,
    CULeftMouseClick,
    CULeftMouseDoubleClick,
    CULeftMouseDown,
    CULeftMouseTripleClick,
    CULeftMouseUp,
    CUMiddleClick,
    CUMove,
    CURightClick,
    CUScreenshot,
    CUScroll,
    CUType,
    CUWait,
    try_parse_json_arguments,
)

################################################################################
# TEST SAFE AS DICT
################################################################################


def test_cu_left_mouse_down_safe_asdict() -> None:
    """Test CULeftMouseDown safe_asdict method."""
    action = CULeftMouseDown(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=(100, 200),
    )
    result = action.safe_asdict()
    assert result == {"xy": (100, 200), "type": "left_mouse_down"}


def test_cu_left_mouse_up_safe_asdict() -> None:
    """Test CULeftMouseUp safe_asdict method."""
    action = CULeftMouseUp(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=(100, 200),
    )
    result = action.safe_asdict()
    assert result == {"xy": (100, 200), "type": "left_mouse_up"}


def test_cu_left_mouse_click_safe_asdict() -> None:
    """Test CULeftMouseClick safe_asdict method."""
    action = CULeftMouseClick(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=(100, 200),
    )
    result = action.safe_asdict()
    assert result == {"xy": (100, 200), "type": "left_mouse_click"}


def test_cu_left_mouse_double_click_safe_asdict() -> None:
    """Test CULeftMouseDoubleClick safe_asdict method."""
    action = CULeftMouseDoubleClick(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=(100, 200),
    )
    result = action.safe_asdict()
    assert result == {"xy": (100, 200), "type": "left_mouse_double_click"}


def test_cu_left_mouse_triple_click_safe_asdict() -> None:
    """Test CULeftMouseTripleClick safe_asdict method."""
    action = CULeftMouseTripleClick(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=(100, 200),
    )
    result = action.safe_asdict()
    assert result == {"xy": (100, 200), "type": "left_mouse_triple_click"}


def test_cu_middle_click_safe_asdict() -> None:
    """Test CUMiddleClick safe_asdict method."""
    action = CUMiddleClick(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=(100, 200),
    )
    result = action.safe_asdict()
    assert result == {"xy": (100, 200), "type": "middle_click"}


def test_cu_right_click_safe_asdict() -> None:
    """Test CURightClick safe_asdict method."""
    action = CURightClick(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=(100, 200),
    )
    result = action.safe_asdict()
    assert result == {"xy": (100, 200), "type": "right_click"}


def test_cu_back_click_safe_asdict() -> None:
    """Test CUBackClick safe_asdict method."""
    action = CUBackClick(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=(100, 200),
    )
    result = action.safe_asdict()
    assert result == {"xy": (100, 200), "type": "back_click"}


def test_cu_forward_click_safe_asdict() -> None:
    """Test CUForwardClick safe_asdict method."""
    action = CUForwardClick(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=(100, 200),
    )
    result = action.safe_asdict()
    assert result == {"xy": (100, 200), "type": "forward_click"}


def test_cu_drag_safe_asdict() -> None:
    """Test CUDrag safe_asdict method."""
    action = CUDrag(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=[(100, 200), (300, 400)],
    )
    result = action.safe_asdict()
    assert result == {"xy": [(100, 200), (300, 400)], "type": "drag"}


def test_cu_keypress_safe_asdict() -> None:
    """Test CUKeypress safe_asdict method."""
    action = CUKeypress(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        keys=["Ctrl", "C"],
    )
    result = action.safe_asdict()
    assert result == {"keys": ["Ctrl", "C"], "type": "keypress"}


def test_cu_keypress_hold_safe_asdict() -> None:
    """Test CUKeypressHold safe_asdict method."""
    action = CUKeypressHold(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        keys=["Shift"],
        duration=1.5,
    )
    result = action.safe_asdict()
    assert result == {
        "keys": ["Shift"],
        "duration": 1.5,
        "type": "keypress_hold",
    }


def test_cu_move_safe_asdict() -> None:
    """Test CUMove safe_asdict method."""
    action = CUMove(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=(100, 200),
    )
    result = action.safe_asdict()
    assert result == {"xy": (100, 200), "type": "move"}


def test_cu_screenshot_safe_asdict() -> None:
    """Test CUScreenshot safe_asdict method."""
    action = CUScreenshot(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
    )
    result = action.safe_asdict()
    assert result == {"type": "screenshot"}


def test_cu_scroll_safe_asdict() -> None:
    """Test CUScroll safe_asdict method."""
    action = CUScroll(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        start_xy=(100, 200),
        distance_xy=(0, 100),
        magnitude=1.0,
        direction="down",
    )
    result = action.safe_asdict()
    assert result == {
        "start_xy": (100, 200),
        "distance_xy": (0, 100),
        "magnitude": 1.0,
        "direction": "down",
        "type": "scroll",
    }


def test_cu_type_safe_asdict() -> None:
    """Test CUType safe_asdict method."""
    action = CUType(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        text="Hello World",
    )
    result = action.safe_asdict()
    assert result == {"text": "Hello World", "type": "type"}


def test_cu_wait_safe_asdict() -> None:
    """Test CUWait safe_asdict method."""
    action = CUWait(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        duration=2.5,
    )
    result = action.safe_asdict()
    assert result == {"duration": 2.5, "type": "wait"}


def test_cu_cursor_position_safe_asdict() -> None:
    """Test CUCursorPosition safe_asdict method."""
    action = CUCursorPosition(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
    )
    result = action.safe_asdict()
    assert result == {"type": "cursor_position"}


################################################################################
# TEST PROPERTIES
################################################################################


def test_cu_action_properties() -> None:
    """Test CUAction properties using CULeftMouseClick as an example."""
    action = CULeftMouseClick(
        environment="browser",
        environment_variable=RuntimeVariable("test", value="test_value"),
        call_id="123",
        xy=(100, 200),
    )

    # Test name property
    assert action.name == "computer_use"

    # Test requires_local_execution property
    assert action.requires_local_execution is True
    action.requires_local_execution = False
    assert action.requires_local_execution is False

    # Test safe_asdict and arguments_as_str
    assert action.safe_asdict() == {
        "xy": (100, 200),
        "type": "left_mouse_click",
    }
    assert action.arguments_as_str == str(
        {"xy": (100, 200), "type": "left_mouse_click"}
    )

    # Test arguments_as_dict
    expected_dict = {
        "xy": (100, 200),
        "type": "left_mouse_click",
        "environment": "browser",
        "return": "test",
    }
    assert action.arguments_as_dict == expected_dict

    # Test returned_arguments
    assert action.returned_arguments == str(
        {"xy": (100, 200), "type": "left_mouse_click"}
    )


################################################################################
# TEST TRY PARSE JSON ARGUMENTS
################################################################################


def test_try_parse_json_arguments_valid_json(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test try_parse_json_arguments function with different input formats."""
    # Test valid JSON input
    json_input = '{"key": "value", "number": 42}'
    result = try_parse_json_arguments(json_input, suppress_warnings=False)
    assert result == {"key": "value", "number": 42}
    assert caplog.records == []


def test_try_parse_json_arguments_valid_dict(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test try_parse_json_arguments function with different input formats."""
    # Test Python dictionary input
    dict_input = "{'key': 'value', 'number': 42}"
    result = try_parse_json_arguments(dict_input, suppress_warnings=False)
    assert result == {"key": "value", "number": 42}
    assert caplog.records[0].message == (
        "Could not parse arguments {'key': 'value', 'number': 42} as JSON, "
        "trying as Python dict."
    )


def test_try_parse_json_arguments_valid_single_quote(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test try_parse_json_arguments function with different input formats."""
    # Test with single quotes converted to double quotes
    single_quote_input = "{'key': 'value'}"
    result = try_parse_json_arguments(
        single_quote_input, suppress_warnings=False
    )
    assert result == {"key": "value"}
    assert caplog.records[0].message == (
        "Could not parse arguments {'key': 'value'} as JSON, "
        "trying as Python dict."
    )


def test_try_parse_json_arguments_valid_double_quote(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test try_parse_json_arguments function with different input formats."""
    # Test with double quotes converted to single quotes
    double_quote_input = '{"key": "value"}'
    result = try_parse_json_arguments(
        double_quote_input, suppress_warnings=False
    )
    assert result == {"key": "value"}
    assert caplog.records == []


def test_try_parse_json_arguments_invalid_input() -> None:
    """Test try_parse_json_arguments function with different input formats."""
    # Test with suppress_errors (should still raise on invalid input)
    invalid_input = "not a valid json or dict"
    with pytest.raises(Exception):  # noqa: B017, PT011
        _ = try_parse_json_arguments(invalid_input, suppress_errors=False)
