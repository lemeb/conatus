"""Tests for Anthropic conversion."""

import json
from pathlib import Path

import pytest
from anthropic.types.beta.beta_raw_message_stream_event import (
    BetaRawMessageStreamEvent,
)
from pydantic import TypeAdapter

from conatus.models.anthropic.conversion import AnthropicConverters
from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
)
from conatus.models.inputs_outputs.messages import AssistantAIMessage
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import IncompleteAIResponse

################################################################################
# FIXTURES
################################################################################

FIXTURE = (
    Path(__file__).parent.parent.parent
    / "fixtures"
    / "mock_messages"
    / "anthropic_stream.json"
)


@pytest.mark.parametrize("filepath", [FIXTURE])
def test_anthropic_stream_to_ai_response(filepath: Path) -> None:
    # Load the raw JSON stream events
    events: list[BetaRawMessageStreamEvent] = json.loads(filepath.read_text())  # pyright: ignore[reportAny]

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
