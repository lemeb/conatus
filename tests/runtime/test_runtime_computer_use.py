"""Tests for computer use functionality in the runtime."""

import sys
from pathlib import Path
from typing import cast

import pytest

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        override,
    )

from conatus.actions.starter_packs import browsing_actions
from conatus.models.inputs_outputs.messages import ToolResponseAIMessage
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
    ComputerUseAction,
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
    CUScroll,
    CUType,
    CUWait,
)
from conatus.runtime.runtime import Runtime
from conatus.utils.browser.simple import SimpleBrowser

THIS_FOLDER = Path(__file__).parent
TESTS_FOLDER = THIS_FOLDER.parent
LISTENER_HTML = TESTS_FOLDER / "fixtures" / "listener.html"
EXAMPLE_COM_HTML = TESTS_FOLDER / "fixtures" / "example_com.html"

################################################################################
# FIXTURES
################################################################################


@pytest.fixture
def browser() -> SimpleBrowser:
    """Create a headless browser for testing.

    Returns:
        A headless browser.
    """
    browser: SimpleBrowser = SimpleBrowser(
        headless=True,
        config={
            "page": {
                "hard_timeout": 0.2,
                "soft_timeout": 0.1,
                "time_delta": 0.05,
                "stability_threshold": 0.01,
            }
        },
    )
    _ = browser.goto(f"file://{LISTENER_HTML}")
    return browser


@pytest.fixture
def runtime_with_browser(browser: SimpleBrowser) -> Runtime:
    """Create a runtime with a browser variable.

    Args:
        browser: A headless browser.

    Returns:
        A runtime with a browser variable.
    """
    return Runtime(
        starting_variables={"browser": browser},
        actions=browsing_actions.actions,
    )


@pytest.fixture
def runtime_without_browser() -> Runtime:
    """Create a runtime without a browser variable.

    Returns:
        A runtime without a browser variable.
    """
    return Runtime(
        starting_variables={"browser": None},
        actions=browsing_actions.actions,
    )


################################################################################
# COMPUTER USE RESPONSE TESTS
################################################################################


def test_computer_use_response_format(runtime_with_browser: Runtime) -> None:
    """Test that computer use responses have the correct format.

    This test verifies that when a computer use action is executed, the response
    contains the expected format with computer_call_output and success fields.
    """
    # Create a tool call for browser_do_nothing
    tool_call = CUWait(
        environment="browser",
        environment_variable=runtime_with_browser.variables["browser"],
        call_id="test_call_id",
        duration=0.001,
    )

    # Execute the tool call
    success, responses = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )

    # Verify the response format
    assert success
    assert len(responses) == 1
    response = responses[0]
    assert isinstance(response, ToolResponseAIMessage)
    assert response.content.keys() == {"computer_call_output", "success"}
    assert response.content["success"] is True
    assert response.content["computer_call_output"]


def test_computer_use_wrong_variable(runtime_without_browser: Runtime) -> None:
    """Test that computer use fails with wrong variable type."""
    tool_call = CUWait(
        environment="browser",
        environment_variable=runtime_without_browser.variables["browser"],
        call_id="test_call_id",
        duration=0.001,
    )

    # Execute the tool call
    success, responses = runtime_without_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )

    # Verify the response format
    assert success is False
    assert len(responses) == 1
    assert responses[0].content.keys() == {"error", "success"}
    error_message = responses[0].content["error"]
    assert isinstance(error_message, str)
    assert (
        "Action browser_do_nothing not found in available actions."
        in error_message
    )


################################################################################
# MOUSE ACTION TESTS
################################################################################


def test_mouse_clicks(runtime_with_browser: Runtime) -> None:
    """Test various mouse click actions."""
    browser_var = runtime_with_browser.variables["browser"]
    browser = cast("SimpleBrowser", browser_var.value)

    tool_call: ComputerUseAction

    # Test left click
    tool_call = CULeftMouseClick(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_left_click",
        xy=(100, 100),
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success
    assert browser.page_title == "left click"

    # Test right click
    tool_call = CURightClick(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_right_click",
        xy=(100, 100),
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success
    assert browser.page_title in {"right click", "auxclick [right]"}

    # Test middle click
    tool_call = CUMiddleClick(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_middle_click",
        xy=(100, 100),
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success
    assert browser.page_title in {"mouseup", "auxclick [middle]"}

    # Test double click
    tool_call = CULeftMouseDoubleClick(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_double_click",
        xy=(100, 100),
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success
    assert browser.page_title == "double click"

    # Test triple click
    tool_call = CULeftMouseTripleClick(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_triple_click",
        xy=(100, 100),
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success
    assert browser.page_title == "triple click"


def test_back_forward_clicks(runtime_with_browser: Runtime) -> None:
    """Test back and forward click actions."""
    browser_var = runtime_with_browser.variables["browser"]
    browser = cast("SimpleBrowser", browser_var.value)

    tool_call: ComputerUseAction | AIToolCall

    # Goto lemonde.html
    tool_call = AIToolCall(
        name="browser_goto",
        returned_arguments={
            "url": f"file://{EXAMPLE_COM_HTML}",
            "browser": "<<var:browser>>",
        },
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )

    # Test back click
    tool_call = CUBackClick(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_back_click",
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title == "Listener"

    # Test forward click
    tool_call = CUForwardClick(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_forward_click",
        xy=(100, 100),
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title == "Example Domain"


def test_mouse_up_down(runtime_with_browser: Runtime) -> None:
    """Test mouse up and down actions."""
    browser_var = runtime_with_browser.variables["browser"]
    browser = cast("SimpleBrowser", browser_var.value)

    tool_call: ComputerUseAction

    # Test mouse down
    tool_call = CULeftMouseDown(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_mouse_down",
        xy=(100, 100),
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title in {"mousedown", "mousemove"}
    # Can be mousemove if it's waiting to determine whether it's a click

    # Test mouse up
    tool_call = CULeftMouseUp(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_mouse_up",
        xy=(100, 100),
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title in {"mouseup", "click"}
    # Can be click if it's waiting to determine whether it's a click


def test_mouse_movement(runtime_with_browser: Runtime) -> None:
    """Test mouse movement actions."""
    browser_var = runtime_with_browser.variables["browser"]
    browser = cast("SimpleBrowser", browser_var.value)

    tool_call: ComputerUseAction

    # Test mouse move
    tool_call = CUMove(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_move",
        xy=(200, 200),
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title == "mousemove"

    # Test mouse drag
    tool_call = CUDrag(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_drag",
        xy=[(100, 100), (200, 200)],
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title in {"left click", "🚚 drag"}
    # On the screen it should appear as "drag"


################################################################################
# SCROLL ACTION TESTS
################################################################################


def test_scroll_actions(runtime_with_browser: Runtime) -> None:
    """Test scroll actions."""
    browser_var = runtime_with_browser.variables["browser"]
    browser = cast("SimpleBrowser", browser_var.value)

    tool_call: ComputerUseAction

    # Click on the page to make sure we have something to scroll
    tool_call = CULeftMouseClick(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_click",
        xy=(100, 100),
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title == "left click"

    # Test scroll with direction
    tool_call = CUScroll(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_scroll",
        direction="up",
        magnitude=0.5,
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title == "wheel"

    # Test precise scroll
    tool_call = CUScroll(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_precise_scroll",
        distance_xy=(50, 50),
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title == "wheel"


################################################################################
# KEYBOARD ACTION TESTS
################################################################################


def test_keyboard_actions(runtime_with_browser: Runtime) -> None:
    """Test keyboard actions."""
    browser_var = runtime_with_browser.variables["browser"]
    browser = cast("SimpleBrowser", browser_var.value)

    tool_call: ComputerUseAction

    # Test keypress
    tool_call = CUKeypress(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_keypress",
        keys=["a"],
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title == "keyup [a]"

    # Test keypress hold
    tool_call = CUKeypressHold(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_keypress_hold",
        keys=["Shift"],
        duration=0.1,
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title == "keyup [Shift]"

    # Test typing
    tool_call = CUType(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_type",
        text="Hello World",
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert browser.page_title == "keyup [d]"


################################################################################
# CURSOR POSITION TESTS
################################################################################


def test_cursor_position(runtime_with_browser: Runtime) -> None:
    """Test cursor position action."""
    browser_var = runtime_with_browser.variables["browser"]

    tool_call = CUCursorPosition(
        environment="browser",
        environment_variable=browser_var,
        call_id="test_cursor_position",
    )
    success, responses = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[tool_call],
    )
    assert success is True
    assert responses[0].content["success"] is True
    assert "computer_call_output" in responses[0].content


################################################################################
# COMPUTER USE CONFIG TESTS
################################################################################


def test_make_computer_use_config_no_browser(
    runtime_without_browser: Runtime,
) -> None:
    """Test make_computer_use_config when no browser is available."""
    config = runtime_without_browser.make_computer_use_config()
    assert config is None


def test_make_computer_use_config_no_dimensions(
    runtime_with_browser: Runtime,
) -> None:
    """Test make_computer_use_config when browser has no display dimensions."""
    browser_var = runtime_with_browser.variables["browser"]

    # Since we can't modify the properties directly, we'll mock the browser
    # to simulate missing dimensions
    class MockBrowser(SimpleBrowser):
        @property
        @override
        def display_width(self) -> int | None:
            return None

        @property
        @override
        def display_height(self) -> int | None:
            return None

    # Replace the browser with our mock
    browser_var.value = MockBrowser(
        headless=True,
        config={
            "page": {
                "hard_timeout": 0.2,
                "soft_timeout": 0.1,
                "time_delta": 0.05,
                "stability_threshold": 0.01,
            }
        },
    )

    with pytest.raises(
        ValueError,
        match="The browser display width and height are not set",
    ):
        _ = runtime_with_browser.make_computer_use_config()


def test_make_computer_use_config_success(
    runtime_with_browser: Runtime,
) -> None:
    """Test make_computer_use_config with valid browser configuration."""
    config = runtime_with_browser.make_computer_use_config()
    assert config is not None
    assert config["environment"] == "browser"
    assert isinstance(config["display_width"], int)
    assert isinstance(config["display_height"], int)
    assert config["environment_variable"].name == "browser"
    assert config["variables_to_hide"] == []


def test_make_computer_use_config_multiple_browsers(
    runtime_with_browser: Runtime,
) -> None:
    """Test make_computer_use_config with multiple browser variables."""
    # Create a second browser
    second_browser = SimpleBrowser(
        headless=True,
        config={
            "page": {
                "hard_timeout": 0.2,
                "soft_timeout": 0.1,
                "time_delta": 0.05,
                "stability_threshold": 0.01,
            }
        },
    )

    # Import the second browser as a variable
    _ = runtime_with_browser.import_variable(second_browser, "browser2")

    config = runtime_with_browser.make_computer_use_config()
    assert config is not None
    assert config["environment"] == "browser"
    assert (
        config["environment_variable"].name == "browser2"
    )  # Most recent browser should be used
    assert len(config["variables_to_hide"]) == 1
    assert (
        config["variables_to_hide"][0].name == "browser"
    )  # First browser should be hidden


################################################################################
# ACTION JSON SCHEMA TESTS
################################################################################


def test_get_action_json_schemas_hide_computer_use(
    runtime_with_browser: Runtime,
) -> None:
    """Test that actions with hide_if_computer_use_mode=True are hidden."""
    # Get schemas in normal mode - should include all actions
    normal_schemas = runtime_with_browser.get_action_json_schemas(
        computer_use_mode=False
    )
    normal_action_names = set(normal_schemas.keys())

    # Get schemas in computer use mode - should exclude hidden actions
    computer_use_schemas = runtime_with_browser.get_action_json_schemas(
        computer_use_mode=True
    )
    computer_use_action_names = set(computer_use_schemas.keys())

    # Verify that computer use mode has fewer actions
    assert len(computer_use_action_names) < len(normal_action_names)

    # Verify that all actions in computer use mode are also in normal mode
    assert computer_use_action_names.issubset(normal_action_names)

    # Verify that browser-specific actions are hidden in computer use mode
    browser_actions = {
        "browser_do_nothing",
        "browser_click",
        "browser_click_node",
        "browser_mousedown",
        "browser_mouseup",
        "browser_mouse_move",
        "browser_drag",
        "browser_scroll",
        "browser_scroll_precise",
        "browser_keypress",
        "browser_type",
        "browser_cursor_position",
    }
    assert not browser_actions.intersection(computer_use_action_names)
