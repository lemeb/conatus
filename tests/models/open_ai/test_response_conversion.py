"""Tests for the OpenAI Responses API."""

import json
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest
from openai.types.responses.response import IncompleteDetails
from openai.types.responses.response_computer_tool_call import (
    ActionClick,
    ActionDoubleClick,
    ActionDrag,
    ActionDragPath,
    ActionKeypress,
    ActionMove,
    ActionScreenshot,
    ActionScroll,
    ActionType,
    ActionWait,
    ResponseComputerToolCall,
)

from conatus.actions.preloaded.browsing import browser_start
from conatus.models.inputs_outputs.messages import (
    SystemAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, AIToolSpecification
from conatus.models.inputs_outputs.tool_calls import (
    ComputerUseConfig,
    CUDrag,
    CUKeypress,
    CULeftMouseClick,
    CULeftMouseDoubleClick,
    CULeftMouseDown,
    CULeftMouseTripleClick,
    CULeftMouseUp,
    CUMove,
    CURightClick,
    CUScreenshot,
    CUScroll,
    CUType,
    CUWait,
)
from conatus.models.open_ai.response_conversion import (
    OpenAIResponseConverters as OAIRConverters,
)
from conatus.runtime.variable import RuntimeVariable
from tests.fixtures.mock_messages.open_ai import (
    ContentCompliance,
    ContentComplianceAsDC,
    ContentComplianceAsTD,
    content_compliance_base_model_schema_response,
    content_compliance_dataclass_list_schema_response,
    content_compliance_dataclass_schema_response,
    content_compliance_markdown,
    content_compliance_td_model_schema_response,
    converted_ai_message_response,
    converted_openai_prompt_with_image_response,
    converted_openai_prompt_with_refusal_response,
    converted_openai_prompt_with_tool_response_response,
    mock_response_with_reasoning,
    mock_response_with_tool_calls_after_processing_response,
    mock_response_with_tool_calls_response,
    openai_prompt_with_image,
    openai_prompt_with_refusal,
    openai_prompt_with_tool_response_response,
    openai_user_messages_response,
    original_prompt,
)

if TYPE_CHECKING:
    from conatus.utils.common_types import JSONType

###############################################################################
# AI PROMPT MESSAGES -> OPENAI PROMPT MESSAGES
###############################################################################


def test_ai_prompt_messages_are_properly_converted() -> None:
    """Test that the AI prompt messages are properly converted."""
    assert (
        OAIRConverters.ai_prompt_messages_to_openai_messages(
            original_prompt.messages
        )
        == openai_user_messages_response
    )


def test_openai_prompt_with_refusal_is_properly_converted() -> None:
    """Test that the openai prompt with refusal is properly converted."""
    assert (
        OAIRConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_refusal.messages
        )
        == converted_openai_prompt_with_refusal_response
    )


def test_openai_response_is_properly_converted() -> None:
    """Test the openai mock response with tool calls."""
    attempted_response = OAIRConverters.openai_response_to_ai_response(
        raw_response=mock_response_with_tool_calls_response,
        prompt=original_prompt,
        return_incomplete=False,
    )
    assert (
        attempted_response
        == mock_response_with_tool_calls_after_processing_response
    )


def test_openai_input_system_message() -> None:
    """Test the openai input system message response."""
    dev_msg = "you do your best"
    user_msg = "what's the weather in Tunis today"
    prompt: AIPrompt = AIPrompt(
        user=user_msg,
        system=dev_msg,
    )
    assert OAIRConverters.ai_prompt_messages_to_openai_messages(
        prompt.messages
    ) == [
        {
            "role": "user",
            "content": [
                {
                    "type": "input_text",
                    "text": user_msg,
                }
            ],
            "type": "message",
        },
    ]
    assert OAIRConverters.system_message_to_openai_message(
        SystemAIMessage(content=dev_msg)
    ) == {
        "role": "system",
        "content": dev_msg,
        "type": "message",
    }


def test_openai_input_user_message() -> None:
    """Test the openai input user message response."""
    user_msg = "what's the weather in Tunis today"
    assert OAIRConverters.ai_prompt_messages_to_openai_messages(
        messages=[
            UserAIMessage(content=user_msg),
        ]
    ) == [
        {
            "role": "user",
            "content": [
                {
                    "type": "input_text",
                    "text": user_msg,
                }
            ],
            "type": "message",
        },
    ]


def test_openai_prompt_with_tool_response_is_properly_converted() -> None:
    """Test the openai prompt with tool response is properly converted."""
    assert (
        OAIRConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_tool_response_response.messages
        )
        == converted_openai_prompt_with_tool_response_response
    )


def test_openai_prompt_with_image_is_properly_converted() -> None:
    """Test the openai prompt with image is properly converted."""
    assert (
        OAIRConverters.ai_prompt_messages_to_openai_messages(
            openai_prompt_with_image.messages
        )
        == converted_openai_prompt_with_image_response
    )


###############################################################################
# OPENAI RESPONSE -> AI RESPONSE
###############################################################################


def test_openai_response_with_reasoning_is_properly_converted() -> None:
    """Test the openai response with reasoning is properly converted."""
    assert (
        OAIRConverters.openai_assistant_message_to_assistant_ai_message(
            oai_response=mock_response_with_reasoning.output
        ).complete()
        == converted_ai_message_response
    )
    assert (
        OAIRConverters.openai_finish_reason_to_finish_reason(
            raw_response=mock_response_with_reasoning,
            message_received=converted_ai_message_response,
        )
        == "stop"
    )
    mock_response_with_reasoning.incomplete_details = IncompleteDetails(
        reason="max_output_tokens",
    )
    assert (
        OAIRConverters.openai_finish_reason_to_finish_reason(
            raw_response=mock_response_with_reasoning,
            message_received=converted_ai_message_response,
        )
        == "length"
    )
    mock_response_with_reasoning.incomplete_details = IncompleteDetails(
        reason="content_filter",
    )
    assert (
        OAIRConverters.openai_finish_reason_to_finish_reason(
            raw_response=mock_response_with_reasoning,
            message_received=converted_ai_message_response,
        )
        == "content_filter"
    )


###############################################################################
# COMPUTER USE ACTION -> OPENAI COMPUTER USE ACTION
###############################################################################


@pytest.fixture
def dummy_cu_config() -> ComputerUseConfig:
    """Return a dummy computer use configuration."""
    return {
        "display_width": 1920,
        "display_height": 1080,
        "display_number": 0,
        "variables_to_hide": [],
        "environment": "browser",
        "environment_variable": RuntimeVariable(
            name="dummy_var", value="dummy_value"
        ),
    }


def test_left_mouse_click_to_openai(dummy_cu_config: ComputerUseConfig) -> None:
    """Test conversion of a left mouse click to an OpenAI tool call.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = CULeftMouseClick(
        xy=(100, 200),
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_click",
    )
    uid = "uid_click"
    result = OAIRConverters.computer_tool_call_to_openai_computer_tool_call(
        action, uid
    )
    assert result == {
        "action": {"button": "left", "type": "click", "x": 100, "y": 200},
        "call_id": "call_click",
        "id": "uid_click",
        "pending_safety_checks": [],
        "status": "completed",
        "type": "computer_call",
    }


@pytest.mark.parametrize(
    "action_cls",
    [CULeftMouseDown, CULeftMouseUp, CULeftMouseTripleClick],
)
def test_non_convertible_actions_return_none(
    action_cls: type[CULeftMouseDown | CULeftMouseUp | CULeftMouseTripleClick],
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test that non-convertible actions return None.

    Args:
        action_cls: The computer use action class.
        dummy_cu_config: A dummy computer use configuration.
    """
    action = action_cls(
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_none",
    )
    result = OAIRConverters.computer_tool_call_to_openai_computer_tool_call(
        action, "uid_none"
    )
    assert result is None


def test_left_mouse_double_click_to_openai(
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of a left mouse double click to an OpenAI tool call.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = CULeftMouseDoubleClick(
        xy=(120, 220),
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_d_click",
    )
    uid = "uid_d_click"
    result = OAIRConverters.computer_tool_call_to_openai_computer_tool_call(
        action, uid
    )
    assert result == {
        "action": {"type": "double_click", "x": 120, "y": 220},
        "call_id": "call_d_click",
        "id": "uid_d_click",
        "pending_safety_checks": [],
        "status": "completed",
        "type": "computer_call",
    }


def test_right_mouse_click_to_openai(
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of a right mouse click to an OpenAI tool call.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = CURightClick(
        xy=(130, 230),
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_right_click",
    )
    uid = "uid_right_click"
    result = OAIRConverters.computer_tool_call_to_openai_computer_tool_call(
        action, uid
    )
    assert result == {
        "action": {"button": "right", "type": "click", "x": 130, "y": 230},
        "call_id": "call_right_click",
        "id": "uid_right_click",
        "pending_safety_checks": [],
        "status": "completed",
        "type": "computer_call",
    }


def test_drag_to_openai(dummy_cu_config: ComputerUseConfig) -> None:
    """Test conversion of a drag action to an OpenAI tool call.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = CUDrag(
        xy=[(10, 20), (30, 40)],
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_drag",
    )
    uid = "uid_drag"
    result = OAIRConverters.computer_tool_call_to_openai_computer_tool_call(
        action, uid
    )
    assert result == {
        "action": {
            "path": [{"x": 10, "y": 20}, {"x": 30, "y": 40}],
            "type": "drag",
        },
        "call_id": "call_drag",
        "id": "uid_drag",
        "pending_safety_checks": [],
        "status": "completed",
        "type": "computer_call",
    }


def test_keypress_to_openai(dummy_cu_config: ComputerUseConfig) -> None:
    """Test conversion of a keypress action to an OpenAI tool call.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = CUKeypress(
        keys=["ctrl", "c"],
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_key",
    )
    uid = "uid_key"
    result = OAIRConverters.computer_tool_call_to_openai_computer_tool_call(
        action, uid
    )
    assert result == {
        "action": {"keys": ["ctrl", "c"], "type": "keypress"},
        "call_id": "call_key",
        "id": "uid_key",
        "pending_safety_checks": [],
        "status": "completed",
        "type": "computer_call",
    }


def test_move_to_openai(dummy_cu_config: ComputerUseConfig) -> None:
    """Test conversion of a move action to an OpenAI tool call.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = CUMove(
        xy=(300, 400),
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_move",
    )
    uid = "uid_move"
    result = OAIRConverters.computer_tool_call_to_openai_computer_tool_call(
        action, uid
    )
    assert result == {
        "action": {"x": 300, "y": 400, "type": "move"},
        "call_id": "call_move",
        "id": "uid_move",
        "pending_safety_checks": [],
        "status": "completed",
        "type": "computer_call",
    }


def test_screenshot_to_openai(dummy_cu_config: ComputerUseConfig) -> None:
    """Test conversion of a screenshot action to an OpenAI tool call.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = CUScreenshot(
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_ss",
    )
    uid = "uid_ss"
    result = OAIRConverters.computer_tool_call_to_openai_computer_tool_call(
        action, uid
    )
    assert result == {
        "action": {"type": "screenshot"},
        "call_id": "call_ss",
        "id": "uid_ss",
        "pending_safety_checks": [],
        "status": "completed",
        "type": "computer_call",
    }


def test_scroll_to_openai(dummy_cu_config: ComputerUseConfig) -> None:
    """Test conversion of a scroll action to an OpenAI tool call.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = CUScroll(
        start_xy=(50, 60),
        distance_xy=(5, 5),
        magnitude=None,
        direction=None,
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_scroll",
    )
    uid = "uid_scroll"
    result = OAIRConverters.computer_tool_call_to_openai_computer_tool_call(
        action, uid
    )
    assert result == {
        "action": {
            "x": 50,
            "y": 60,
            "scroll_x": 5,
            "scroll_y": 5,
            "type": "scroll",
        },
        "call_id": "call_scroll",
        "id": "uid_scroll",
        "pending_safety_checks": [],
        "status": "completed",
        "type": "computer_call",
    }


def test_type_to_openai(dummy_cu_config: ComputerUseConfig) -> None:
    """Test conversion of a type action to an OpenAI tool call.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = CUType(
        text="hello",
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_type",
    )
    uid = "uid_type"
    result = OAIRConverters.computer_tool_call_to_openai_computer_tool_call(
        action, uid
    )
    assert result == {
        "action": {"text": "hello", "type": "type"},
        "call_id": "call_type",
        "id": "uid_type",
        "pending_safety_checks": [],
        "status": "completed",
        "type": "computer_call",
    }


def test_wait_to_openai(dummy_cu_config: ComputerUseConfig) -> None:
    """Test conversion of a wait action to an OpenAI tool call.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = CUWait(
        duration=1.5,
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_wait",
    )
    uid = "uid_wait"
    result = OAIRConverters.computer_tool_call_to_openai_computer_tool_call(
        action, uid
    )
    assert result == {
        "action": {"type": "wait"},
        "call_id": "call_wait",
        "id": "uid_wait",
        "pending_safety_checks": [],
        "status": "completed",
        "type": "computer_call",
    }


def test_openai_click_to_computer_use_action(
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of an OpenAI click to a computer use action.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    openai_click = ActionClick(button="left", type="click", x=150, y=250)
    action = OAIRConverters.openai_computer_tool_click_to_computer_use_action(
        openai_click, dummy_cu_config, "call_click_rev"
    )
    assert action == CULeftMouseClick(
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_click_rev",
        xy=(150, 250),
    )
###############################################################################
# OPENAI -> COMPUTER USE ACTION
###############################################################################


def _create_openai_computer_tool_call(
    action: ActionClick
    | ActionDoubleClick
    | ActionDrag
    | ActionKeypress
    | ActionMove
    | ActionScreenshot
    | ActionScroll
    | ActionType
    | ActionWait,
    action_name: str,
) -> ResponseComputerToolCall:
    return ResponseComputerToolCall(
        action=action,
        id=f"uid_{action_name}",
        call_id=f"call_{action_name}",
        pending_safety_checks=[],
        status="completed",
        type="computer_call",
    )



def test_openai_double_click_to_computer_use_action(
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of an OpenAI double click to a computer use action.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = OAIRConverters.openai_computer_tool_call_to_computer_tool_call(
        _create_openai_computer_tool_call(
            ActionDoubleClick(type="double_click", x=200, y=300), "dc"
        ),
        dummy_cu_config,
        "call_dc",
    )
    assert action == CULeftMouseDoubleClick(
        xy=(200, 300),
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_dc",
    )


def test_openai_drag_to_computer_use_action(
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of an OpenAI drag action to a computer use action.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = OAIRConverters.openai_computer_tool_call_to_computer_tool_call(
        _create_openai_computer_tool_call(
            ActionDrag(
                path=[ActionDragPath(x=10, y=20), ActionDragPath(x=30, y=40)],
                type="drag",
            ),
            "drag",
        ),
        dummy_cu_config,
        "call_drag",
    )
    assert action == CUDrag(
        xy=[(10, 20), (30, 40)],
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_drag",
    )


def test_openai_keypress_to_computer_use_action(
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of an OpenAI keypress action to a computer use action.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = OAIRConverters.openai_computer_tool_call_to_computer_tool_call(
        _create_openai_computer_tool_call(
            ActionKeypress(keys=["ctrl", "c"], type="keypress"), "key"
        ),
        dummy_cu_config,
        "call_key",
    )
    assert action == CUKeypress(
        keys=["ctrl", "c"],
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_key",
    )


def test_openai_move_to_computer_use_action(
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of an OpenAI move action to a computer use action.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = OAIRConverters.openai_computer_tool_call_to_computer_tool_call(
        _create_openai_computer_tool_call(
            ActionMove(x=300, y=400, type="move"), "move"
        ),
        dummy_cu_config,
        "call_move",
    )
    assert action == CUMove(
        xy=(300, 400),
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_move",
    )


def test_openai_screenshot_to_computer_use_action(
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of an OpenAI screenshot action to a computer use action.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = OAIRConverters.openai_computer_tool_call_to_computer_tool_call(
        _create_openai_computer_tool_call(
            ActionScreenshot(type="screenshot"), "ss"
        ),
        dummy_cu_config,
        "call_ss",
    )
    assert action == CUScreenshot(
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_ss",
    )


def test_openai_scroll_to_computer_use_action(
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of an OpenAI scroll action to a computer use action.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = OAIRConverters.openai_computer_tool_call_to_computer_tool_call(
        _create_openai_computer_tool_call(
            ActionScroll(x=50, y=60, scroll_x=5, scroll_y=5, type="scroll"),
            "scroll",
        ),
        dummy_cu_config,
        "call_scroll",
    )
    assert action == CUScroll(
        start_xy=(50, 60),
        distance_xy=(5, 5),
        magnitude=None,
        direction=None,
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_scroll",
    )


def test_openai_type_to_computer_use_action(
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of an OpenAI type action to a computer use action.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = OAIRConverters.openai_computer_tool_call_to_computer_tool_call(
        _create_openai_computer_tool_call(
            ActionType(text="hello", type="type"), "type"
        ),
        dummy_cu_config,
        "call_type",
    )
    assert action == CUType(
        text="hello",
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_type",
    )


def test_openai_wait_to_computer_use_action(
    dummy_cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of an OpenAI wait action to a computer use action.

    Args:
        dummy_cu_config: A dummy computer use configuration.
    """
    action = OAIRConverters.openai_computer_tool_call_to_computer_tool_call(
        _create_openai_computer_tool_call(ActionWait(type="wait"), "wait"),
        dummy_cu_config,
        "call_wait",
    )
    assert action == CUWait(
        duration=None,
        environment=dummy_cu_config["environment"],
        environment_variable=dummy_cu_config["environment_variable"],
        call_id="call_wait",
    )


###############################################################################
# TOOLS -> OPENAI TOOLS
###############################################################################


@pytest.fixture
def dummy_tools() -> list[AIToolSpecification]:
    return [
        AIToolSpecification(
            name="dummy_tool",
            json_schema_pydantic_model=browser_start.pydantic_models.json_schema,
            strict_mode=True,
        )
    ]


TEST_FOLDER: Path = Path(__file__).parent.parent.parent
with (TEST_FOLDER / "fixtures/mock_messages/openai_tools_response_0.json").open(
    "r"
) as file:
    OPENAI_TOOLS_RESPONSE0 = cast(
        "list[dict[str, JSONType]]",
        json.load(file),
    )
with (TEST_FOLDER / "fixtures/mock_messages/openai_tools_response_1.json").open(
    "r"
) as file:
    OPENAI_TOOLS_RESPONSE1 = cast(
        "list[dict[str, JSONType]]",
        json.load(file),
    )


def test_tools_to_openai_tools(dummy_tools: list[AIToolSpecification]) -> None:
    """Test conversion of tools to OpenAI tools."""
    prompt = AIPrompt(
        user="What is the capital of France?",
        tools=dummy_tools,
    )
    openai_tools = OAIRConverters.ai_prompt_tools_to_openai_tools(prompt)
    assert openai_tools == OPENAI_TOOLS_RESPONSE0


def test_tools_to_openai_tools_with_computer_use_config(
    dummy_tools: list[AIToolSpecification], dummy_cu_config: ComputerUseConfig
) -> None:
    """Test conversion of tools to OpenAI tools with a computer use config."""
    prompt = AIPrompt(
        user="What is the capital of France?",
        tools=dummy_tools,
        computer_use_config=dummy_cu_config,
    )
    openai_tools = OAIRConverters.ai_prompt_tools_to_openai_tools(prompt)
    assert openai_tools == OPENAI_TOOLS_RESPONSE1


###############################################################################
# OUTPUT SCHEMA -> OPENAI OUTPUT SCHEMA
###############################################################################


@pytest.fixture
def prompt_with_output_schema_base_model() -> AIPrompt[ContentCompliance]:
    """A prompt with a base model output schema."""
    return AIPrompt(
        user="hi",
        output_schema=ContentCompliance,
    )


def test_conversion_of_output_schema_to_openai_output_schema(
    prompt_with_output_schema_base_model: AIPrompt[ContentCompliance],
) -> None:
    """Test the conversion of output schema to openai output schema."""
    attempted_schema, conversion_was_necessary = (
        OAIRConverters.convert_output_schema_to_openai_output_schema(
            prompt_with_output_schema_base_model.output_schema_type_adapter,  # pyright: ignore[reportArgumentType]
            strict_mode=True,
        )
    )

    assert attempted_schema == content_compliance_base_model_schema_response
    assert conversion_was_necessary is False


@pytest.fixture
def prompt_with_output_schema_td() -> AIPrompt[ContentComplianceAsTD]:
    """A prompt with a TypedDict output schema."""
    return AIPrompt(
        user="hi",
        output_schema=ContentComplianceAsTD,
    )


def test_conversion_of_output_schema_to_openai_output_schema_td(
    prompt_with_output_schema_td: AIPrompt[ContentComplianceAsTD],
) -> None:
    """Test the conversion of output schema to openai output schema."""
    attempted_schema, conversion_was_necessary = (
        OAIRConverters.convert_output_schema_to_openai_output_schema(
            prompt_with_output_schema_td.output_schema_type_adapter,  # pyright: ignore[reportArgumentType]
            strict_mode=True,
        )
    )

    assert attempted_schema == content_compliance_td_model_schema_response
    assert conversion_was_necessary is False


@pytest.fixture
def prompt_with_output_schema_dataclass() -> AIPrompt[ContentComplianceAsDC]:
    """A prompt with a dataclass output schema."""
    return AIPrompt(
        user="hi",
        output_schema=ContentComplianceAsDC,
    )


def test_conversion_of_output_schema_to_openai_output_schema_dataclass(
    prompt_with_output_schema_dataclass: AIPrompt[ContentComplianceAsDC],
) -> None:
    """Test the conversion of output schema to openai output schema."""
    attempted_schema, conversion_was_necessary = (
        OAIRConverters.convert_output_schema_to_openai_output_schema(
            prompt_with_output_schema_dataclass.output_schema_type_adapter,  # pyright: ignore[reportArgumentType]
            strict_mode=True,
        )
    )

    assert attempted_schema == content_compliance_dataclass_schema_response

    assert (
        prompt_with_output_schema_dataclass.to_markdown()
        == content_compliance_markdown
    )
    assert conversion_was_necessary is False


@pytest.fixture
def prompt_with_output_schema_dataclass_list() -> AIPrompt[
    list[ContentComplianceAsDC]
]:
    """A prompt with a dataclass list output schema."""
    return AIPrompt(
        user="hi",
        output_schema=list[ContentComplianceAsDC],
    )


def test_conversion_of_output_schema_to_openai_output_schema_dataclass_list(
    prompt_with_output_schema_dataclass_list: AIPrompt[
        list[ContentComplianceAsDC]
    ],
) -> None:
    """Test the conversion of output schema to openai output schema."""
    attempted_schema, conversion_was_necessary = (
        OAIRConverters.convert_output_schema_to_openai_output_schema(
            prompt_with_output_schema_dataclass_list.output_schema_type_adapter,  # pyright: ignore[reportArgumentType]
            strict_mode=True,
        )
    )

    assert attempted_schema == content_compliance_dataclass_list_schema_response
    assert conversion_was_necessary is True


def test_conversion_of_none_output_schema() -> None:
    """Test the conversion of none output schema."""
    attempted_schema, conversion_was_necessary = (
        OAIRConverters.convert_output_schema_to_openai_output_schema(
            None, strict_mode=True
        )
    )
    assert attempted_schema is None
    assert conversion_was_necessary is False
