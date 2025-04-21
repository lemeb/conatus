"""Testing the conversion of Conatus messages to Google GenAI messages."""

import pytest
from google.genai import types  # pyright: ignore[reportMissingTypeStubs]

from conatus.models.google.conversion import GoogleConverters
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import IncompleteAIResponse
from tests.fixtures.google import (
    dim_lights_impl,
    google_conv1_ai_response,
    google_conv1_prompt,
    google_conv1_stream_response,
    google_conv2_ai_prompt,
    google_conv2_expected_output,
    google_conv2_raw_response_stream,
    google_conv_0_ai_response,
    google_conv_0_call_args,
    google_conv_0_raw_response_as_bm,
    google_conv_0_system,
    google_conv_0_user,
    power_disco_ball_impl,
    start_music_impl,
)

################################################################################
# FIXTURES
################################################################################


@pytest.fixture
def conv0_prompt() -> AIPrompt:
    """The prompt for the first conversation."""
    return AIPrompt(
        google_conv_0_user,
        system=google_conv_0_system,
        actions=[power_disco_ball_impl, start_music_impl, dim_lights_impl],
    )


################################################################################
# AI PROMPT TO GOOGLE MESSAGES
################################################################################


def test_ai_prompt_to_google_messages(conv0_prompt: AIPrompt) -> None:
    """Test the conversion of a Conatus prompt to Google GenAI messages."""
    messages = GoogleConverters.ai_prompt_to_google_messages(
        conv0_prompt.messages
    )
    messages_as_dicts = [m.model_dump() for m in messages]
    assert messages_as_dicts == google_conv_0_call_args["messages"]


def test_ai_prompt_tools_to_google_tools(conv0_prompt: AIPrompt) -> None:
    """Test the conversion of a Conatus prompt to Google GenAI tools."""
    tools = GoogleConverters.ai_prompt_tools_to_google_tools(conv0_prompt)
    assert tools == google_conv_0_call_args["tools"]


################################################################################
# GOOGLE RESPONSE TO AI RESPONSE
################################################################################


def test_google_converters_response_to_ai_response(
    conv0_prompt: AIPrompt,
) -> None:
    """Test the conversion of a Google GenAI response to a Conatus response."""
    response = GoogleConverters.google_response_to_ai_response(
        google_conv_0_raw_response_as_bm, conv0_prompt
    ).complete()
    assert response == google_conv_0_ai_response


def test_google_converters_response_to_ai_response_stream() -> None:
    """Test the conversion of a Google GenAI response to a Conatus response."""
    response = IncompleteAIResponse(prompt=google_conv1_prompt)
    for chunk in google_conv1_stream_response:
        response += GoogleConverters.google_response_to_ai_response(
            types.GenerateContentResponse(**chunk),  # pyright: ignore[reportArgumentType]
            google_conv1_prompt,
        )
    assert response.complete() == google_conv1_ai_response


def test_converters_response_to_ai_response_stream_output_schema() -> None:
    """Test the conversion of a Google GenAI response to a Conatus response."""
    response = IncompleteAIResponse(prompt=google_conv2_ai_prompt)
    for chunk in google_conv2_raw_response_stream:
        response += GoogleConverters.google_response_to_ai_response(
            types.GenerateContentResponse(**chunk),  # pyright: ignore[reportArgumentType]
            google_conv2_ai_prompt,
        )
    r = response.complete(output_schema_was_converted_to_item_object=True)
    assert r.structured_output == google_conv2_expected_output
