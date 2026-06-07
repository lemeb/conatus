"""Tests for Anthropic conversion."""
# Fine not to have perfect docstrings
# ruff: noqa: DOC201

import json
from pathlib import Path
from typing import cast

import pytest
from anthropic.types.beta.beta_message import BetaMessage
from anthropic.types.beta.beta_raw_message_stream_event import (
    BetaRawMessageStreamEvent,
)
from anthropic.types.beta.beta_text_block import BetaTextBlock
from anthropic.types.beta.beta_thinking_block import BetaThinkingBlock
from anthropic.types.beta.beta_tool_use_block import BetaToolUseBlock
from anthropic.types.beta.beta_usage import BetaUsage
from pydantic import BaseModel, TypeAdapter

from conatus.actions import action
from conatus.models.anthropic.conversion import AnthropicConverters
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentReasoningPart,
    AssistantAIMessageContentRefusalPart,
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
    IncompleteAssistantAIMessageContentToolCallPart,
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AssistantAIMessage,
    ToolResponseAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import IncompleteAIResponse
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
    ComputerUseConfig,
    CUCursorPosition,
    CUDrag,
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
)
from conatus.runtime.runtime import Runtime
from conatus.runtime.variable import RuntimeVariable
from conatus_common._types import ParamType
from tests.fixtures.mock_messages.anthropic_stream import (
    mock_response,
    mock_response_thinking,
    mock_response_thinking_redacted,
)

################################################################################
# FIXTURES
################################################################################

SIMPLE_FIXTURE = (
    Path(__file__).parent.parent.parent
    / "fixtures"
    / "mock_messages"
    / "anthropic_stream.json"
)


@pytest.fixture
def simple_fixture_path() -> Path:
    """Fixture for the simple Anthropic stream JSON file."""
    return SIMPLE_FIXTURE


THINKING_FIXTURE = (
    Path(__file__).parent.parent.parent
    / "fixtures"
    / "mock_messages"
    / "anthropic_stream_thinking.json"
)


@pytest.fixture
def thinking_fixture_path() -> Path:
    """Fixture for the Anthropic stream JSON file with thinking."""
    return THINKING_FIXTURE


REDACTED_THINKING_FIXTURE = (
    Path(__file__).parent.parent.parent
    / "fixtures"
    / "mock_messages"
    / "anthropic_stream_thinking_redacted.json"
)


@pytest.fixture
def redacted_thinking_fixture_path() -> Path:
    """Fixture for the Anthropic stream JSON file with redacted thinking."""
    return REDACTED_THINKING_FIXTURE


@pytest.fixture
def cu_config() -> ComputerUseConfig:
    """Create a computer use config for testing."""
    return {
        "display_width": 1920,
        "display_height": 1080,
        "environment": "browser",
        "environment_variable": RuntimeVariable(
            name="test_env", value="test_env"
        ),
        "variables_to_hide": [],
    }


@pytest.fixture
def string_schema() -> TypeAdapter[ParamType]:
    return cast("TypeAdapter[ParamType]", TypeAdapter[str](str))


################################################################################
# ANTHROPIC CU TOOL TO COMPUTER TOOL CALL CONVERSIONS
################################################################################


def test_anthropic_cu_keypress_conversion(cu_config: ComputerUseConfig) -> None:
    """Test conversion of Anthropic keypress action."""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "key", "text": "Ctrl+A"},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CUKeypress)
    assert tool_call.keys == ["Ctrl", "A"]
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


def test_anthropic_cu_keypress_hold_conversion(
    cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of Anthropic keypress hold action."""
    duration = 1.5
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "hold_key", "text": "Shift", "duration": duration},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CUKeypressHold)
    assert tool_call.keys == ["Shift"]
    assert tool_call.duration == duration
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


def test_anthropic_cu_type_conversion(cu_config: ComputerUseConfig) -> None:
    """Test conversion of Anthropic type action."""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "type", "text": "Hello, world!"},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CUType)
    assert tool_call.text == "Hello, world!"
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


def test_anthropic_cu_mouse_move_conversion(
    cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of Anthropic mouse move action."""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "mouse_move", "coordinate": [100, 200]},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CUMove)
    assert tool_call.xy == (100, 200)
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


def test_anthropic_cu_scroll_conversion(cu_config: ComputerUseConfig) -> None:
    """Test conversion of Anthropic scroll action."""
    magnitude = 100
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={
            "action": "scroll",
            "scroll_direction": "down",
            "scroll_amount": magnitude,
            "coordinate": [100, 200],
        },
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CUScroll)
    assert tool_call.start_xy == (100, 200)
    assert tool_call.direction == "down"
    assert tool_call.magnitude == magnitude
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


def test_anthropic_cu_click_conversion(cu_config: ComputerUseConfig) -> None:
    """Test conversion of Anthropic click actions."""
    # Left click
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "left_click", "coordinate": [100, 200]},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CULeftMouseClick)
    assert tool_call.xy == (100, 200)
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"

    # Right click
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "right_click", "coordinate": [100, 200]},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CURightClick)
    assert tool_call.xy == (100, 200)

    # Middle click
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "middle_click", "coordinate": [100, 200]},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CUMiddleClick)
    assert tool_call.xy == (100, 200)


def test_anthropic_cu_double_triple_click_conversion(
    cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of Anthropic double and triple click actions."""
    # Double click
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "double_click", "coordinate": [100, 200]},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CULeftMouseDoubleClick)
    assert tool_call.xy == (100, 200)

    # Triple click
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "triple_click", "coordinate": [100, 200]},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CULeftMouseTripleClick)
    assert tool_call.xy == (100, 200)


def test_anthropic_cu_drag_conversion(cu_config: ComputerUseConfig) -> None:
    """Test conversion of Anthropic drag action."""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={
            "action": "left_click_drag",
            "start_coordinate": [100, 200],
            "coordinate": [300, 400],
        },
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CUDrag)
    assert tool_call.xy == [(100, 200), (300, 400)]
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


def test_anthropic_cu_wait_conversion(cu_config: ComputerUseConfig) -> None:
    """Test conversion of Anthropic wait action."""
    duration = 1.5
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "wait", "duration": duration},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CUWait)
    assert tool_call.duration == duration
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


def test_anthropic_cu_screenshot_conversion(
    cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of Anthropic screenshot action."""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "screenshot"},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CUScreenshot)
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


def test_anthropic_cu_cursor_position_conversion(
    cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of Anthropic cursor position action."""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "cursor_position"},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CUCursorPosition)
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


def test_anthropic_cu_mouse_down_conversion(
    cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of Anthropic left mouse down action."""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "left_mouse_down", "coordinate": [100, 200]},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CULeftMouseDown)
    assert tool_call.xy == (100, 200)
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


def test_anthropic_cu_mouse_up_conversion(
    cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of Anthropic left mouse up action."""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "left_mouse_up", "coordinate": [100, 200]},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CULeftMouseUp)
    assert tool_call.xy == (100, 200)
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


################################################################################
# ANTHROPIC STREAM TO AI RESPONSE CONVERSION
################################################################################


def test_anthropic_stream_to_ai_response(simple_fixture_path: Path) -> None:
    # Load the raw JSON stream events
    events: list[BetaRawMessageStreamEvent] = json.loads(  # pyright: ignore[reportAny]
        simple_fixture_path.read_text()
    )

    # Build an empty prompt
    # (the converter only needs the .computer_use_config field)

    model = "claude-3-7-sonnet-20250219"
    prompt = AIPrompt(user="test")

    # Accumulate into an IncompleteAIResponse
    ai_resp = IncompleteAIResponse(prompt=prompt)
    for ev in events:
        # Parse each event into the pydantic model
        chunk: BetaRawMessageStreamEvent = TypeAdapter[
            BetaRawMessageStreamEvent
        ](BetaRawMessageStreamEvent).validate_python(ev)
        # Convert the chunk; pass prompt.computer_use_config (None here)
        partial = AnthropicConverters.anthropic_chunk_to_incomplete_ai_response(
            chunk, prompt, model_name=model
        )
        ai_resp += partial
        assert len(ai_resp.complete().tool_calls) <= 1

    # Complete the streamed response into a full AIResponse
    full = ai_resp.complete()
    assert full == mock_response

    # It should be an AssistantAIMessage
    assert isinstance(full.message_received, AssistantAIMessage)

    # The first content part should be text, and start with the thinking header
    text_parts = [
        p
        for p in full.message_received.content
        if isinstance(p, AssistantAIMessageContentTextPart)
    ]
    assert text_parts, "no text parts found"
    assert text_parts[0].text.startswith("# Current Thinking")

    # There should be exactly one tool call part for the browser scroll
    tool_parts = [
        p
        for p in full.message_received.content
        if isinstance(p, AssistantAIMessageContentToolCallPart)
    ]
    assert len(tool_parts) == 1
    tool = tool_parts[0].tool_call

    # Check that the tool call has the expected id, name, and arguments
    assert tool.call_id == "toolu_id123"
    assert tool.name == "browser_scroll"
    # The returned_arguments should reconstruct the JSON from the deltas
    # and at least contain the direction and relative magnitude
    assert '"direction": "down"' in tool.arguments_as_str
    assert '"magnitude_relative": 0.5' in tool.arguments_as_str

    # The finish_reason for a "tool_use" stop_reason should be "tool_calls"
    assert full.finish_reason == "tool_calls"


def test_anthropic_stream_to_ai_response_thinking(
    thinking_fixture_path: Path,
) -> None:
    model = "claude-3-7-sonnet-20250219"
    prompt = AIPrompt(user="test")

    events: list[BetaRawMessageStreamEvent] = json.loads(  # pyright: ignore[reportAny]
        thinking_fixture_path.read_text()
    )

    # Build an empty prompt
    # (the converter only needs the .computer_use_config field)

    ai_resp = IncompleteAIResponse(prompt=prompt)
    for ev in events:
        # Parse each event into the pydantic model
        chunk: BetaRawMessageStreamEvent = TypeAdapter[
            BetaRawMessageStreamEvent
        ](BetaRawMessageStreamEvent).validate_python(ev)
        # Convert the chunk; pass prompt.computer_use_config (None here)
        partial = AnthropicConverters.anthropic_chunk_to_incomplete_ai_response(
            chunk, prompt, model_name=model
        )
        ai_resp += partial
        assert len(ai_resp.complete().tool_calls) <= 1

    # Complete the streamed response into a full AIResponse
    full = ai_resp.complete()
    assert full == mock_response_thinking


def test_anthropic_stream_to_ai_response_thinking_redacted(
    redacted_thinking_fixture_path: Path,
) -> None:
    model = "claude-3-7-sonnet-20250219"
    prompt = AIPrompt(user="test")

    # Load the raw JSON stream events
    events: list[BetaRawMessageStreamEvent] = json.loads(  # pyright: ignore[reportAny]
        redacted_thinking_fixture_path.read_text()
    )

    # Build an empty prompt
    # (the converter only needs the .computer_use_config field)

    # Accumulate into an IncompleteAIResponse
    ai_resp = IncompleteAIResponse(prompt=prompt)
    for ev in events:
        # Parse each event into the pydantic model
        chunk: BetaRawMessageStreamEvent = TypeAdapter[
            BetaRawMessageStreamEvent
        ](BetaRawMessageStreamEvent).validate_python(ev)
        # Convert the chunk; pass prompt.computer_use_config (None here)
        partial = AnthropicConverters.anthropic_chunk_to_incomplete_ai_response(
            chunk, prompt, model_name=model
        )
        ai_resp += partial
        assert len(ai_resp.complete().tool_calls) <= 1

    # Complete the streamed response into a full AIResponse
    full = ai_resp.complete()
    assert full == mock_response_thinking_redacted


################################################################################
# ANTHROPIC STOP REASON TO FINISH REASON CONVERSION
################################################################################


def test_anthropic_stop_reason_conversion() -> None:
    """Test conversion of Anthropic stop reasons to finish reasons."""
    assert (
        AnthropicConverters.anthropic_stop_reason_to_finish_reason("end_turn")
        == "stop"
    )
    assert (
        AnthropicConverters.anthropic_stop_reason_to_finish_reason("max_tokens")
        == "length"
    )
    assert (
        AnthropicConverters.anthropic_stop_reason_to_finish_reason(
            "stop_sequence"
        )
        == "stop"
    )
    assert (
        AnthropicConverters.anthropic_stop_reason_to_finish_reason("tool_use")
        == "tool_calls"
    )
    assert (
        AnthropicConverters.anthropic_stop_reason_to_finish_reason(None) is None
    )


################################################################################
# ANTHROPIC USAGE TO COMPLETION USAGE CONVERSION
################################################################################


def test_anthropic_usage_conversion() -> None:
    """Test conversion of Anthropic usage to completion usage."""
    input_tokens = 100
    output_tokens = 200
    cache_creation_input_tokens = 10
    cache_read_input_tokens = 20
    usage = BetaUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cache_creation_input_tokens=cache_creation_input_tokens,
        cache_read_input_tokens=cache_read_input_tokens,
    )

    converted = AnthropicConverters.anthropic_usage_to_completion_usage(
        usage, model_name="claude-3-7-sonnet-20250219"
    )

    assert converted.model_name == "claude-3-7-sonnet-20250219"
    assert converted.prompt_tokens == input_tokens
    assert converted.completion_tokens == output_tokens
    assert converted.total_tokens == input_tokens + output_tokens
    assert converted.cached_used_tokens == cache_read_input_tokens
    assert converted.cached_created_tokens == cache_creation_input_tokens
    assert not converted.usage_was_never_given


################################################################################
# ANTHROPIC MESSAGE TO AI MESSAGE CONVERSION
################################################################################


def test_anthropic_message_conversion() -> None:
    """Test conversion of Anthropic message to AI message."""
    # Create a message with text and thinking blocks
    message = BetaMessage(
        id="msg_123",
        content=[
            BetaTextBlock(
                type="text",
                text="Hello, world!",
            ),
            BetaThinkingBlock(
                type="thinking",
                thinking="I'm thinking about this...",
                signature="sig_123",
            ),
        ],
        model="claude-3-7-sonnet-20250219",
        role="assistant",
        stop_reason=None,
        stop_sequence=None,
        type="message",
        usage=BetaUsage(
            input_tokens=10,
            output_tokens=20,
            cache_creation_input_tokens=0,
            cache_read_input_tokens=0,
        ),
    )

    converted = AnthropicConverters.anthropic_message_to_ai_message(
        message
    ).complete()

    assert len(converted.content) == 1 + 1
    assert isinstance(converted.content[0], AssistantAIMessageContentTextPart)
    assert converted.content[0].text == "Hello, world!"
    assert isinstance(
        converted.content[1], AssistantAIMessageContentReasoningPart
    )
    assert converted.content[1].reasoning == "I'm thinking about this..."
    assert converted.content[1].uid == "sig_123"


def test_anthropic_cu_mouse_click_conversion(
    cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of Anthropic left mouse click action."""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "left_click", "coordinate": [100, 200]},
    )

    tool_call = AnthropicConverters.anthropic_computer_use_block_to_tool_call(
        block, cu_config
    )

    assert isinstance(tool_call, CULeftMouseClick)
    assert tool_call.xy == (100, 200)
    assert tool_call.environment_variable == RuntimeVariable(
        name="test_env", value="test_env"
    )
    assert tool_call.environment == cu_config["environment"]
    assert tool_call.call_id == "toolu_123"


################################################################################
# ANTHROPIC BLOCK TO ASSISTANT MESSAGE PARTS CONVERSION
################################################################################


def test_anthropic_block_to_assistant_msg_parts_tool_use() -> None:
    """Test conversion of Anthropic tool use block to assistant message parts"""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="some_tool",
        type="tool_use",
        input={"param1": "value1", "param2": "value2"},
    )

    parts = AnthropicConverters.anthropic_block_to_assistant_msg_parts(
        block=block,
        cu_config=None,
        model="claude-3-7-sonnet-20250219",
    )

    assert len(parts) == 1
    assert isinstance(parts[0], IncompleteAssistantAIMessageContentToolCallPart)
    assert parts[0].tool_call.call_id == "toolu_123"
    assert parts[0].tool_call.name == "some_tool"
    assert (
        parts[0].tool_call.returned_arguments
        == "{'param1': 'value1', 'param2': 'value2'}"
    )
    assert parts[0].uid == "toolu_123"


def test_anthropic_block_to_assistant_msg_parts_empty_tool_use() -> None:
    """Test conversion of Anthropic tool use block with empty input."""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="some_tool",
        type="tool_use",
        input={},
    )

    parts = AnthropicConverters.anthropic_block_to_assistant_msg_parts(
        block=block,
        cu_config=None,
        model="claude-3-7-sonnet-20250219",
    )

    assert len(parts) == 1
    assert isinstance(parts[0], IncompleteAssistantAIMessageContentToolCallPart)
    assert parts[0].tool_call.call_id == "toolu_123"
    assert parts[0].tool_call.name == "some_tool"
    assert not parts[0].tool_call.returned_arguments
    assert parts[0].uid == "toolu_123"


def test_anthropic_block_to_assistant_msg_parts_computer_tool_use(
    cu_config: ComputerUseConfig,
) -> None:
    """Test conversion of computer tool use block to assistant message parts."""
    block = BetaToolUseBlock(
        id="toolu_123",
        name="computer",
        type="tool_use",
        input={"action": "left_click", "coordinate": [100, 200]},
    )

    parts = AnthropicConverters.anthropic_block_to_assistant_msg_parts(
        block=block,
        cu_config=cu_config,
        model="claude-3-7-sonnet-20250219",
    )

    assert len(parts) == 1
    assert isinstance(parts[0], AssistantAIMessageContentToolCallPart)
    assert isinstance(parts[0].tool_call, CULeftMouseClick)
    assert parts[0].tool_call.xy == (100, 200)
    assert parts[0].uid == "toolu_123"


################################################################################
# AI MESSAGE TO ANTHROPIC MESSAGE CONVERSION
################################################################################


def test_ai_prompt_to_anthropic_messages() -> None:
    """Test conversion of AI prompt to Anthropic messages."""

    # Create a conversation with different message types
    messages: list[
        UserAIMessage | AssistantAIMessage | ToolResponseAIMessage
    ] = [
        UserAIMessage(content="Hello!"),
        AssistantAIMessage(
            content=[AssistantAIMessageContentTextPart(text="Hi!")]
        ),
        ToolResponseAIMessage(
            tool_name="some_tool",
            tool_call_id="toolu_123",
            content={"result": "Tool response"},
            success=True,
        ),
    ]

    converted = AnthropicConverters.ai_prompt_to_anthropic_messages(messages)

    assert converted == [
        {"content": "Hello!", "role": "user"},
        {"content": [{"text": "Hi!", "type": "text"}], "role": "assistant"},
        {
            "content": [
                {
                    "tool_use_id": "toolu_123",
                    "content": '{"result": "Tool response"}',
                    "type": "tool_result",
                    "is_error": False,
                }
            ],
            "role": "user",
        },
    ]


def test_ai_message_to_anthropic_message() -> None:
    """Test conversion of AI message to Anthropic message."""
    # Test UserAIMessage conversion
    user_message = UserAIMessage(content="Hello!")
    converted = AnthropicConverters.ai_message_to_anthropic_message(
        user_message
    )
    assert converted == {"content": "Hello!", "role": "user"}

    # Test AssistantAIMessage conversion
    assistant_message = AssistantAIMessage(
        content=[AssistantAIMessageContentTextPart(text="Hi!")]
    )
    converted = AnthropicConverters.ai_message_to_anthropic_message(
        assistant_message
    )
    assert converted == {
        "content": [{"text": "Hi!", "type": "text"}],
        "role": "assistant",
    }

    # Test ToolResponseAIMessage conversion
    tool_response = ToolResponseAIMessage(
        tool_name="some_tool",
        tool_call_id="toolu_123",
        content={"result": "Tool response"},
        success=True,
    )
    converted = AnthropicConverters.ai_message_to_anthropic_message(
        tool_response
    )
    assert converted == {
        "content": [
            {
                "tool_use_id": "toolu_123",
                "content": '{"result": "Tool response"}',
                "type": "tool_result",
                "is_error": False,
            }
        ],
        "role": "user",
    }


def test_user_ai_message_to_anthropic_message() -> None:
    """Test conversion of user AI message to Anthropic message."""
    # Test string content
    message = UserAIMessage(content="Hello!")
    converted = AnthropicConverters.user_ai_message_to_anthropic_message(
        message
    )
    assert converted == {"content": "Hello!", "role": "user"}

    # Test content parts
    message = UserAIMessage(
        content=[
            UserAIMessageContentTextPart(text="Hello!"),
            UserAIMessageContentImagePart(
                image_data="base64data", is_base64=True
            ),
        ]
    )
    converted = AnthropicConverters.user_ai_message_to_anthropic_message(
        message
    )
    assert converted == {
        "content": [
            {"text": "Hello!", "type": "text"},
            {
                "source": {
                    "data": "base64data",
                    "media_type": "image/jpeg",
                    "type": "base64",
                },
                "type": "image",
            },
        ],
        "role": "user",
    }


def test_user_ai_msg_content_parts_to_anthropic_content_parts() -> None:
    """Test conversion of user AI msg parts to Anthropic content parts."""
    content_parts: list[
        UserAIMessageContentImagePart | UserAIMessageContentTextPart
    ] = [
        UserAIMessageContentTextPart(text="Hello!"),
        UserAIMessageContentImagePart(image_data="base64data", is_base64=True),
        UserAIMessageContentImagePart(
            image_data="https://example.com/image.jpg", is_base64=False
        ),
    ]
    converted = AnthropicConverters.user_ai_msg_content_parts_to_anthropic_content_parts(  # noqa: E501
        content_parts
    )
    assert converted == [
        {"text": "Hello!", "type": "text"},
        {
            "source": {
                "data": "base64data",
                "media_type": "image/jpeg",
                "type": "base64",
            },
            "type": "image",
        },
        {
            "source": {
                "url": "https://example.com/image.jpg",
                "type": "url",
            },
            "type": "image",
        },
    ]


def test_assistant_ai_message_to_anthropic_message() -> None:
    """Test conversion of assistant AI message to Anthropic message."""
    message = AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(text="Hello!"),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id="toolu_123",
                    name="some_tool",
                    returned_arguments='{"param": "value"}',
                )
            ),
            AssistantAIMessageContentRefusalPart(refusal="I can't do that"),
            AssistantAIMessageContentReasoningPart(
                reasoning="I'm thinking...",
                uid="sig_123",
            ),
            AssistantAIMessageContentReasoningPart(
                reasoning="Redacted thought",
                is_redacted=True,
            ),
        ]
    )
    converted = AnthropicConverters.assistant_ai_message_to_anthropic_message(
        message
    )
    assert converted == {
        "content": [
            {"text": "Hello!", "type": "text"},
            {
                "id": "toolu_123",
                "name": "some_tool",
                "input": {"param": "value"},
                "type": "tool_use",
            },
            {"text": "I can't do that", "type": "text"},
            {
                "thinking": "I'm thinking...",
                "type": "thinking",
                "signature": "sig_123",
            },
            {
                "data": "Redacted thought",
                "type": "redacted_thinking",
            },
        ],
        "role": "assistant",
    }


def test_tool_response_ai_message_to_anthropic_message() -> None:
    """Test conversion of tool response AI message to Anthropic message."""
    # Test successful response
    message = ToolResponseAIMessage(
        tool_name="some_tool",
        tool_call_id="toolu_123",
        content={"result": "Success"},
        success=True,
    )
    converted = (
        AnthropicConverters.tool_response_ai_message_to_anthropic_message(
            message
        )
    )
    assert converted == {
        "tool_use_id": "toolu_123",
        "content": '{"result": "Success"}',
        "type": "tool_result",
        "is_error": False,
    }

    # Test error response
    message = ToolResponseAIMessage(
        tool_name="some_tool",
        tool_call_id="toolu_123",
        content={"error": "Failed"},
        success=False,
    )
    converted = (
        AnthropicConverters.tool_response_ai_message_to_anthropic_message(
            message
        )
    )
    assert converted == {
        "tool_use_id": "toolu_123",
        "content": '{"error": "Failed"}',
        "type": "tool_result",
        "is_error": True,
    }


def test_tool_response_ai_message_to_anthropic_message_computer_use() -> None:
    """Test conversion of tool response to Anthropic message for CU."""
    # Test computer use output response
    message = ToolResponseAIMessage(
        tool_name="computer",
        tool_call_id="toolu_123",
        content={"computer_use_output": "base64_image_data"},
        success=True,
        for_computer_use=True,
    )
    converted = (
        AnthropicConverters.tool_response_ai_message_to_anthropic_message(
            message
        )
    )
    assert converted == {
        "tool_use_id": "toolu_123",
        "content": [
            {
                "source": {
                    "data": "base64_image_data",
                    "media_type": "image/jpeg",
                    "type": "base64",
                },
                "type": "image",
            }
        ],
        "type": "tool_result",
        "is_error": False,
    }


################################################################################
# TOOLS TO ANTHROPIC TOOLS CONVERSION
################################################################################


def test_ai_prompt_tools_to_anthropic_tools() -> None:
    """Test conversion of AI prompt tools to Anthropic tools."""

    @action
    def mock_fn(param: str) -> str:
        return param  # pragma: no cover

    runtime = Runtime(actions=[mock_fn])

    prompt = AIPrompt(user="test")
    converted = AnthropicConverters.ai_prompt_tools_to_anthropic_tools(prompt)
    assert converted == []

    # Test with function tools
    prompt = AIPrompt(user="test", tools=runtime.get_tool_specifications())
    converted = AnthropicConverters.ai_prompt_tools_to_anthropic_tools(prompt)
    assert len(converted) == 1
    assert converted[0]["name"] == (
        "test_ai_prompt_tools_to_anthropic_tools-<locals>-mock_fn"
    )
    assert converted[0].get("input_schema") == {
        "properties": {
            "param": {
                "title": "Param",
                "description": "(type: str) <No description>",
                "type": "string",
            },
        },
        "required": ["param"],
        "type": "object",
        "additionalProperties": False,
    }

    # Test with computer use config
    prompt = AIPrompt(
        user="test",
        computer_use_config={
            "display_width": 1920,
            "display_height": 1080,
            "environment": "browser",
            "environment_variable": RuntimeVariable(
                name="test_env", value="test_env"
            ),
            "variables_to_hide": [],
        },
        actions=[mock_fn],
    )
    converted = AnthropicConverters.ai_prompt_tools_to_anthropic_tools(prompt)
    assert converted == [
        {
            "name": "test_ai_prompt_tools_to_anthropic_tools-<locals>-mock_fn",
            "description": "<No description>",
            "input_schema": {
                "properties": {
                    "param": {
                        "title": "Param",
                        "description": "(type: str) <No description>",
                        "type": "string",
                    }
                },
                "required": ["param"],
                "type": "object",
                "additionalProperties": False,
            },
        },
        {
            "name": "computer",
            "display_height_px": 1080,
            "display_width_px": 1920,
            "type": "computer_20250124",
        },
    ]


################################################################################
# OUTPUT SCHEMA TO ANTHROPIC TOOL CONVERSION
################################################################################


def test_convert_output_schema_to_anthropic_tool(
    string_schema: TypeAdapter[ParamType],
) -> None:
    """Test conversion of output schema to Anthropic tool."""
    # Test with None input
    result = AnthropicConverters.convert_output_schema_to_anthropic_tool(None)
    assert result == (None, False)

    tool_param, conversion_was_necessary = (
        AnthropicConverters.convert_output_schema_to_anthropic_tool(
            string_schema
        )
    )
    assert tool_param == {
        "description": "<No description>",
        "input_schema": {
            "additionalProperties": False,
            "properties": {"item": {"type": "string"}},
            "required": ["item"],
            "type": "object",
        },
        "name": "item",
    }
    assert conversion_was_necessary is True


def test_convert_output_schema_to_anthropic_tool_complex_object() -> None:
    # Test with a complex object schema
    class ComplexModel(BaseModel):
        """A complex model for testing."""

        name: str
        age: int
        is_active: bool = True

    complex_schema = cast(
        "TypeAdapter[ParamType]", TypeAdapter[ComplexModel](ComplexModel)
    )
    tool_param, conversion_was_necessary = (
        AnthropicConverters.convert_output_schema_to_anthropic_tool(
            complex_schema
        )
    )
    assert tool_param == {
        "name": "ComplexModel",
        "description": "A complex model for testing.",
        "input_schema": {
            "properties": {
                "name": {"title": "Name", "type": "string"},
                "age": {"title": "Age", "type": "number"},
                "is_active": {
                    "description": "<No description> -- Default: True",
                    "title": "Is Active",
                    "type": ("boolean", "null"),
                },
            },
            "required": ["name", "age", "is_active"],
            "type": "object",
            "additionalProperties": False,
        },
    }
    assert conversion_was_necessary is False


def test_convert_output_schema_to_anthropic_tool_strict_mode(
    string_schema: TypeAdapter[ParamType],
) -> None:
    # Test with strict mode disabled
    tool_param, conversion_was_necessary = (
        AnthropicConverters.convert_output_schema_to_anthropic_tool(
            string_schema, strict_mode=False
        )
    )
    assert tool_param is not None
    assert conversion_was_necessary is True
    assert tool_param == {
        "name": "item",
        "description": "<No description>",
        "input_schema": {
            "properties": {"item": {"type": "string"}},
            "type": "object",
        },
    }
