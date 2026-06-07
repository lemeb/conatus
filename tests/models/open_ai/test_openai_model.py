"""Tests for the OpenAI model."""

import json
import os
import sys
from dataclasses import dataclass

import pytest
from openai import NOT_GIVEN, AsyncOpenAI

from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
)
from conatus.models.inputs_outputs.messages import (
    AssistantAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
)
from conatus.models.inputs_outputs.usage import CompletionUsage
from conatus.models.open_ai.open_ai import (
    DEFAULT_OPENAI_MAX_TOKENS,
    DEFAULT_OPENAI_TRUNCATION,
    OpenAIModel,
    OpenAIModelConfig,
    OpenAIModelResponseSpec,
)
from conatus_common._types import NotGiven
from conatus_common.errors import AIModelAPIKeyMissingError
from tests.fixtures.mock_messages.open_ai import (
    original_prompt_no_tool_calls,
    prompt_with_previous_and_new_messages,
)

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )


def runs_in_xdist() -> bool:
    """Check if we are running in xdist.

    Returns:
        True if we are running in xdist, False otherwise.
    """
    return os.environ.get("PYTEST_XDIST_WORKER") is not None


@pytest.fixture
def openai_model() -> OpenAIModel:
    """Get an OpenAI model.

    Returns:
        The OpenAI model.
    """
    return OpenAIModel(client=AsyncOpenAI(api_key="fake"), model_name="gpt-4o")


@pytest.fixture
def api_key() -> str:
    """Get an API key.

    Returns:
        The API key.
    """
    return "fake"


def test_openai_model_get_api_key_gets_from_os_env(api_key: str) -> None:
    """Test the OpenAI model get API key."""

    os.environ["OPENAI_API_KEY"] = api_key
    os.environ["ALWAYS_USE_MOCK"] = "false"

    model = OpenAIModel(model_name="gpt-4o")
    assert model.client.api_key == api_key


def test_openai_model_get_api_key_fails_no_os_env() -> None:
    """Test the OpenAI model get API key."""

    os.environ["ALWAYS_USE_MOCK"] = "false"
    del os.environ["OPENAI_API_KEY"]
    os.environ["TEST_DO_NOT_LOAD_DOTENV"] = "true"

    with pytest.raises(AIModelAPIKeyMissingError):
        _ = OpenAIModel(model_name="gpt-4o")

    del os.environ["TEST_DO_NOT_LOAD_DOTENV"]


def test_openai_model_get_api_key_fails_no_cls_var() -> None:
    """Test the OpenAI model get API key."""

    os.environ["ALWAYS_USE_MOCK"] = "false"

    api_key_env_var = OpenAIModel.api_key_env_variable
    OpenAIModel.api_key_env_variable = None  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]
    with pytest.raises(
        ValueError,
        match="You need to set the `api_key_env_variable` class attribute ",
    ):
        _ = OpenAIModel(model_name="gpt-4o")
    OpenAIModel.api_key_env_variable = api_key_env_var


def test_openai_model_with_config(api_key: str) -> None:
    """Test the OpenAI model with config."""

    os.environ["ALWAYS_USE_MOCK"] = "false"

    first_model = OpenAIModel(model_name="gpt-4o", api_key=api_key)
    assert first_model.config.model_name == "gpt-4o"
    second_model = first_model.with_config(
        model_config=OpenAIModelConfig(model_name="gpt-4o-mini")
    )
    assert second_model.config.model_name == "gpt-4o-mini"
    third_model = second_model.with_config(
        model_config={"model_name": "computer-use-preview"}
    )
    assert third_model.config.model_name == "computer-use-preview"


def test_openai_model_types_default_model_name() -> None:
    """Test the OpenAI model types default model name."""

    os.environ["OPENAI_API_KEY"] = "fake"

    assert OpenAIModel.default_model_name(None) is None

    model = OpenAIModel(model_type="chat")
    assert model.config.model_name == "gpt-4.1"

    model = OpenAIModel(model_type="execution")
    assert model.config.model_name == "o4-mini"

    model = OpenAIModel(model_type="computer_use")
    assert model.config.model_name == "computer-use-preview"

    model = OpenAIModel(model_type="reasoning")
    assert model.config.model_name == "o3"

    model = OpenAIModel(model_type="something_else")  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
    assert model.config.model_name == "gpt-4o"

    del os.environ["OPENAI_API_KEY"]


def test_openai_swaps_tokens_when_o_model(api_key: str) -> None:
    """Test the OpenAI model swaps tokens when o_model is given."""

    os.environ["ALWAYS_USE_MOCK"] = "false"

    model = OpenAIModel(
        model_name="o1-mini",
        api_key=api_key,
        model_config={"max_tokens": 100},
        uses_chat_completion_api=True,
    )
    assert model.config.model_name == "o1-mini"
    assert model.model_config.get_kwargs("cc") == {
        "max_completion_tokens": 100,
        "max_tokens": NOT_GIVEN,
    }


def test_openai_model_reconcile_config(api_key: str) -> None:
    """Test the OpenAI model with config."""

    os.environ["ALWAYS_USE_MOCK"] = "false"

    assert (
        OpenAIModel(
            model_config=OpenAIModelConfig(
                model_name="gpt-4o-mini", api_key=api_key
            )
        ).config.model_name
        == "gpt-4o-mini"
    )


def test_openai_model_to_kwargs_no_args(api_key: str) -> None:
    """Test the OpenAI model to_kwargs method with no arguments.

    This should give us the specification.
    """

    os.environ["ALWAYS_USE_MOCK"] = "false"

    assert OpenAIModel(api_key=api_key).model_config.get_kwargs("cc") == {
        "max_tokens": DEFAULT_OPENAI_MAX_TOKENS,
    }


def test_openai_model_get_kwargs_with_spec_cc(api_key: str) -> None:
    """Test the OpenAI model to_kwargs method with a specification.

    Should do the same thing.
    """

    os.environ["ALWAYS_USE_MOCK"] = "false"

    assert OpenAIModel(api_key=api_key).model_config.get_kwargs("cc") == {
        "max_tokens": DEFAULT_OPENAI_MAX_TOKENS,
    }


def test_openai_model_get_kwargs_with_spec_response(api_key: str) -> None:
    """Test the OpenAI model to_kwargs method with a specification.

    Should do the same thing.
    """

    os.environ["ALWAYS_USE_MOCK"] = "false"

    assert OpenAIModel(api_key=api_key).model_config.get_kwargs("response") == {
        "max_output_tokens": DEFAULT_OPENAI_MAX_TOKENS,
        "truncation": DEFAULT_OPENAI_TRUNCATION,
    }


def test_openai_model_to_kwargs_with_spec_and_not_given(api_key: str) -> None:
    """Test to_kwargs method with a specification and a sentinel."""

    os.environ["ALWAYS_USE_MOCK"] = "false"

    assert OpenAIModel(api_key=api_key).model_config.get_kwargs("cc") == {
        "max_tokens": DEFAULT_OPENAI_MAX_TOKENS,
    }


def test_openai_model_call_with_mock() -> None:
    """Test the OpenAI model call with mock."""

    assert OpenAIModel(
        model_config=OpenAIModelConfig(use_mock=True),
        uses_chat_completion_api=True,
    ).call(prompt=original_prompt_no_tool_calls) == AIResponse(
        prompt=original_prompt_no_tool_calls,
        message_received=AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(text="hi, how are you?"),
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        call_id="mock_tool_call_id",
                        name="mock_function_name",
                        returned_arguments="mock_arguments",
                        type="function",
                    )
                ),
            ],
            role="assistant",
            refusal=None,
        ),
        finish_reason="stop",
        usage=CompletionUsage(
            model_name="gpt-4o",
            prompt_tokens=101,
            completion_tokens=102,
            total_tokens=203,
            usage_was_never_given=False,
        ),
        uid="mock_id",
    )


def test_openai_model_call_within_response_callback() -> None:
    """Test the OpenAI model call with mock."""

    container: list[str] = []

    def prompt_callback(data: str) -> None:
        container.append(data)

    _ = OpenAIModel(
        model_config=OpenAIModelConfig(use_mock=True),
        uses_chat_completion_api=True,
    ).call(
        prompt=original_prompt_no_tool_calls,
        prompt_log_callback=prompt_callback,
    )

    assert container[0] == (
        '{"messages": [{"role": "user", "content": "What is the sum of 2222 '
        'and 3828? Think before speaking."}], "model_name": "gpt-4o", '
        '"tools": null, "output_schema": null, "config_kwargs":'
        ' {"max_tokens": 4096}}'
    )


def test_openai_response_model_call_properly_filter_messages() -> None:
    container: list[str] = []

    def prompt_callback(data: str) -> None:
        container.append(data)

    _ = OpenAIModel(
        model_config=OpenAIModelConfig(use_mock=True),
        uses_chat_completion_api=False,
    ).call(
        prompt=prompt_with_previous_and_new_messages,
        prompt_log_callback=prompt_callback,
    )

    loaded_data = json.loads(container[0])  # pyright: ignore[reportAny]
    assert len(loaded_data["messages"]) == 1  # pyright: ignore[reportAny]
    assert loaded_data["config_kwargs"]["previous_response_id"] == "id_00000"


def test_openai_cc_model_call_does_not_filter_messages() -> None:
    container: list[str] = []

    def prompt_callback(data: str) -> None:
        container.append(data)

    _ = OpenAIModel(
        model_config=OpenAIModelConfig(use_mock=True),
        uses_chat_completion_api=True,
    ).call(
        prompt=prompt_with_previous_and_new_messages,
        prompt_log_callback=prompt_callback,
    )

    loaded_data = json.loads(container[0])  # pyright: ignore[reportAny]
    assert len(loaded_data["messages"]) == 1 + 1  # pyright: ignore[reportAny]
    kwargs = loaded_data.get("config_kwargs")  # pyright: ignore[reportAny]
    assert kwargs is not None
    assert kwargs.get("previous_response_id") is None  # pyright: ignore[reportAny]


def test_get_kwargs() -> None:
    """Test the to_kwargs method."""
    assert OpenAIModelConfig().get_kwargs("cc") == {
        "max_tokens": DEFAULT_OPENAI_MAX_TOKENS,
    }

    assert OpenAIModelConfig().get_kwargs("response") == {
        "max_output_tokens": DEFAULT_OPENAI_MAX_TOKENS,
        "truncation": DEFAULT_OPENAI_TRUNCATION,
    }
    assert OpenAIModelConfig(
        reasoning_effort="high", reasoning_summary="detailed"
    ).get_kwargs("response") == {
        "max_output_tokens": DEFAULT_OPENAI_MAX_TOKENS,
        "truncation": DEFAULT_OPENAI_TRUNCATION,
        "reasoning": {"effort": "high", "summary": "detailed"},
    }


def test_to_kwargs_with_response_spec() -> None:
    """Test the to_kwargs method with a response spec."""

    assert OpenAIModelConfig().to_kwargs(
        specification=OpenAIModelResponseSpec,
        not_given_sentinel=NOT_GIVEN,
    ) == {
        "truncation": DEFAULT_OPENAI_TRUNCATION,
    }


def test_to_kwargs_with_response_spec_and_argument_mapping() -> None:
    """Test the to_kwargs method with a response spec."""

    assert OpenAIModelConfig().to_kwargs(
        specification=OpenAIModelResponseSpec,
        not_given_sentinel=NOT_GIVEN,
        argument_mapping={
            "max_tokens": "max_output_tokens",
            "max_tokens_yes_of_course": "max_output_tokens",
        },
    ) == {
        "max_output_tokens": DEFAULT_OPENAI_MAX_TOKENS,
        "truncation": DEFAULT_OPENAI_TRUNCATION,
    }


def test_to_kwargs_with_spec_and_not_given() -> None:
    """Test the to_kwargs method."""

    class MySpecTD(TypedDict):
        temperature: float
        max_tokens: int
        timeout: float | NotGiven | None

    assert OpenAIModelConfig().to_kwargs(
        specification=MySpecTD,
        not_given_sentinel=NOT_GIVEN,
    ) == {
        "max_tokens": DEFAULT_OPENAI_MAX_TOKENS,
    }


def test_to_kwargs_fails_no_typed_dict() -> None:
    """Test the to_kwargs method."""

    @dataclass
    class MySpec:
        temperature: float
        max_tokens: int
        timeout: float | NotGiven | None

    with pytest.raises(
        TypeError,
        match="The specification must be a TypedDict",
    ):
        _ = OpenAIModelConfig().to_kwargs(
            specification=MySpec,
            not_given_sentinel=NOT_GIVEN,
        )


def test_openai_model_simple_call_with_mock() -> None:
    """Test the OpenAI model simple call with mock."""

    os.environ["ALWAYS_USE_MOCK"] = "false"

    assert (
        OpenAIModel(
            model_config=OpenAIModelConfig(use_mock=True),
            uses_chat_completion_api=True,
        ).simple_call("blah")
        == OpenAIModel._default_mock_msg  # pyright: ignore[reportPrivateUsage]
    )


def test_openai_model_simple_call_with_mock_stream(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Test the OpenAI model simple call with mock."""
    model = OpenAIModel(
        model_config=OpenAIModelConfig(stdout_mode="preview", use_mock=True),
        uses_chat_completion_api=True,
    )
    prompt = AIPrompt(user="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    assert "\x1b[90mWaiting for response from gpt-4o...\x1b[0m" in records.out
    assert "\x1b[90mMessage: Sure thing! \n" in records.out


def test_openai_model_simple_call_with_mock_stream_response_api(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Test the OpenAI model simple call with mock."""
    model = OpenAIModel(
        model_config=OpenAIModelConfig(stdout_mode="preview", use_mock=True),
    )
    prompt = AIPrompt(user="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    assert "\x1b[90mWaiting for response from gpt-4o...\x1b[0m" in records.out
    if not runs_in_xdist():  # pragma: no branch
        # NOTE: Weird behavior in xdist, so we don't run in it then.
        assert "\x1b[90mMessage: <thinking></thinking>\n" in records.out


def test_openai_model_simple_call_with_mock_stream_and_no_model_name(
    capsys: pytest.CaptureFixture[str],
) -> None:
    model = OpenAIModel(
        model_config=OpenAIModelConfig(stdout_mode="preview", use_mock=True),
        uses_chat_completion_api=True,
    )
    model.config.model_name = None  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]
    prompt = AIPrompt(user="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    assert "\x1b[90mWaiting for response from model...\x1b[0m" in records.out
    # NOTE: Weird behavior in xdist, so we don't run in it then.
    if not runs_in_xdist():  # pragma: no branch
        assert "\x1b[90mMessage: Sure thing! \n" in records.out


def test_openai_model_simple_call_with_mock_stream_and_no_model_response_api(
    capsys: pytest.CaptureFixture[str],
) -> None:
    model = OpenAIModel(
        model_config=OpenAIModelConfig(stdout_mode="preview", use_mock=True),
    )
    model.config.model_name = None  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]
    prompt = AIPrompt(user="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    assert "\x1b[90mWaiting for response from model...\x1b[0m" in records.out
    if not runs_in_xdist():  # pragma: no branch
        # NOTE: Weird behavior in xdist, so we don't run in it then.
        assert "\x1b[90mMessage: <thinking></thinking>\n" in records.out


def test_openai_model_simple_call_with_mock_stream_silent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Test the OpenAI model simple call with mock."""
    model = OpenAIModel(
        model_config=OpenAIModelConfig(stdout_mode="silent", use_mock=True),
        uses_chat_completion_api=True,
    )
    prompt = AIPrompt(user="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    assert not records.out


def test_openai_model_simple_call_with_mock_stream_response_api_silent(
    capsys: pytest.CaptureFixture[str],
) -> None:
    model = OpenAIModel(
        model_config=OpenAIModelConfig(stdout_mode="silent", use_mock=True),
    )
    prompt = AIPrompt(user="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    assert not records.out


def test_openai_model_simple_call_with_mock_stream_normal(
    capsys: pytest.CaptureFixture[str],
) -> None:
    """Test the OpenAI model simple call with mock."""
    model = OpenAIModel(
        model_config=OpenAIModelConfig(stdout_mode="normal", use_mock=True),
        uses_chat_completion_api=True,
    )
    prompt = AIPrompt(user="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    if not runs_in_xdist():  # pragma: no branch
        # NOTE: Weird behavior in xdist, so we don't run in it then.
        assert (
            "The AI is responding, hang tight... "
            "(We have received 3 chunks so far)" in records.out
        )


def test_openai_model_simple_call_with_mock_stream_normal_response_api(
    capsys: pytest.CaptureFixture[str],
) -> None:
    model = OpenAIModel(
        model_config=OpenAIModelConfig(stdout_mode="normal", use_mock=True),
    )
    prompt = AIPrompt(user="blah")
    _ = model.call_stream(prompt)
    records = capsys.readouterr()
    if not runs_in_xdist():  # pragma: no branch
        # NOTE: Weird behavior in xdist, so we don't run in it then.
        assert (
            "The AI is responding, hang tight... "
            "(We have received 3 chunks so far)" in records.out
        )


def test_copy_with_config(api_key: str) -> None:
    model = OpenAIModel(api_key=api_key)
    model_with_same_client = model.with_config(
        model_config=OpenAIModelConfig(
            model_name="gpt-4o-mini", api_key=api_key
        )
    )
    assert model_with_same_client.config.model_name == "gpt-4o-mini"
    assert model.config.model_name == "gpt-4o"
    assert model.client == model_with_same_client.client


def test_copy_with_config_inplace(api_key: str) -> None:
    model = OpenAIModel(api_key=api_key)
    assert model.config.model_name == "gpt-4o"
    _ = model.with_config(
        model_config=OpenAIModelConfig(
            model_name="gpt-4o-mini", api_key=api_key
        ),
        inplace=True,
    )
    assert model.config.model_name == "gpt-4o-mini"


def test_new_openai_model_with_same_client(
    openai_model: OpenAIModel, api_key: str
) -> None:
    os.environ["ALWAYS_USE_MOCK"] = "false"

    model = openai_model
    model_with_same_client = OpenAIModel(
        client=model.client,
        model_name="o1-preview",
        api_key=api_key,
    )
    if not runs_in_xdist():  # pragma: no branch
        # NOTE: Weird behavior in xdist, so we don't run in it then.
        assert model.client == model_with_same_client.client
        assert model_with_same_client.config.model_name == "o1-preview"
        assert model.config.model_name == "gpt-4o"


def test_new_openai_model_with_no_client_passed_and_get_default_anyway(
    api_key: str,
) -> None:
    os.environ["ALWAYS_USE_MOCK"] = "false"
    os.environ["OPENAI_API_KEY"] = api_key

    model = OpenAIModel()
    model_with_same_client = OpenAIModel(
        model_name="o1-preview",
        get_default_client_if_not_given=True,
    )
    assert model.client is not None
    assert model_with_same_client.client is not None
    assert model_with_same_client.config.model_name == "o1-preview"
    assert model.config.model_name == "gpt-4o"
    del os.environ["OPENAI_API_KEY"]


def test_new_openai_model_with_no_client_at_all(api_key: str) -> None:
    os.environ["OPENAI_API_KEY"] = api_key
    os.environ["ALWAYS_USE_MOCK"] = "false"

    model = OpenAIModel()
    model_with_same_client = OpenAIModel(
        model_name="o1-preview",
        get_default_client_if_not_given=False,
    )
    assert model.client is not None
    assert model_with_same_client.client is None
    assert model_with_same_client.config.model_name == "o1-preview"
    assert model.config.model_name == "gpt-4o"
    del os.environ["OPENAI_API_KEY"]
