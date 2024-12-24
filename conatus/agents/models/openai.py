"""Interface with OpenAI's API."""

import os
import time
from typing import TYPE_CHECKING, Literal, overload

from openai.types.chat.chat_completion import ChatCompletion, Choice
from openai.types.chat.chat_completion_developer_message_param import (
    ChatCompletionDeveloperMessageParam,
)
from openai.types.chat.chat_completion_message import ChatCompletionMessage
from openai.types.chat.chat_completion_tool_param import ChatCompletionToolParam
from openai.types.chat.chat_completion_user_message_param import (
    ChatCompletionUserMessageParam,
)
from openai.types.completion_usage import CompletionUsage

from conatus.agents.prompt import DEVELOPER_MESSAGE, Prompt
from conatus.utils.errors import OpenAIAPIKeyMissingError
from conatus.utils.logger import logger

if TYPE_CHECKING:
    from openai.types.chat.chat_completion_message_param import (
        ChatCompletionMessageParam,
    )

try:
    from openai import OpenAI
except ImportError as e:
    from conatus.utils.errors import MissingDependencyError

    msg = (
        "You need to install the `openai` package to use the OpenAI API.\n"
        "You can install it by installing the `conatus[openai]` extra:\n"
        "- with pip: `pip install conatus[openai]`\n"
        "- with uv: `uv add conatus[openai]`"
    )
    raise MissingDependencyError(msg) from e

DEFAULT_OPENAI_MODEL = "gpt-4o"


class OpenAIModel:
    """OpenAI model."""

    name: str
    supports_images: bool = True
    client: OpenAI
    use_mock: bool = False

    @staticmethod
    def _get_api_key() -> str:
        if "OPENAI_API_KEY" not in os.environ:
            msg = "You need to set the OPENAI_API_KEY environment variable.\n"
            raise OpenAIAPIKeyMissingError(msg)
        return os.environ["OPENAI_API_KEY"]

    def __init__(
        self,
        model: str = DEFAULT_OPENAI_MODEL,
        *,
        client: OpenAI | None = None,
        api_key: str | None = None,
        use_mock: bool = False,
    ) -> None:
        """Initialize the OpenAI model client.

        Args:
            model: The model to use.
            api_key: The API key to use. If not provided, it will be read from
                the OPENAI_API_KEY environment variable.
            use_mock: Whether to use a mock client.
            client: The client to use. If not provided, a new client will be
                created.
        """
        logger.info("Initializing OpenAI model: %s", model)
        self.name = model
        api_key = api_key or self._get_api_key()
        self.client = client or OpenAI(
            api_key=api_key if not use_mock else None
        )
        self.use_mock = use_mock

    @overload
    def simple_call(
        self,
        prompt: str,
        *,
        developer_message: str | None = None,
        get_raw_response: Literal[False],
    ) -> str: ...

    @overload
    def simple_call(
        self,
        prompt: str,
        *,
        developer_message: str | None = None,
        get_raw_response: Literal[True],
    ) -> ChatCompletion: ...

    def simple_call(
        self,
        prompt: str,
        *,
        developer_message: str | None = None,
        get_raw_response: bool = False,
    ) -> str | ChatCompletion:
        """Simple call to the OpenAI API. Useful for testing.

        Args:
            prompt: The prompt to send to the OpenAI API.
            developer_message: The developer message to send to the OpenAI API.
            get_raw_response: Whether to get the raw response from the OpenAI
                API.

        Returns:
            The response from the OpenAI API, or a mock response if the use_mock
                flag is set.
        """
        messages: list[ChatCompletionMessageParam] = []
        if developer_message is not None:
            messages.append(
                ChatCompletionDeveloperMessageParam(
                    content=developer_message,
                    role="developer",
                )
            )
        messages.append(
            ChatCompletionUserMessageParam(
                content=prompt,
                role="user",
            )
        )
        response = (
            self.client.chat.completions.create(
                model=self.name,
                messages=messages,
            )
            if not self.use_mock
            else MockChatCompletion("hi, how are you?")
        )
        if get_raw_response:
            return response
        return response.choices[0].message.content or ""

    def call_one_step(
        self,
        prompt: Prompt,
        tools: list[ChatCompletionToolParam],
    ) -> ChatCompletion:
        """Call the OpenAI API for one step.

        Args:
            prompt: The prompt to send to the OpenAI API.
            tools: The tools to use.

        Returns:
            The response from the OpenAI API.
        """
        model = self.name
        developer_message = ChatCompletionDeveloperMessageParam(
            content=DEVELOPER_MESSAGE,
            role="developer",
        )
        user_message = ChatCompletionUserMessageParam(
            content=repr(prompt),
            role="user",
        )
        messages: list[ChatCompletionMessageParam] = [
            developer_message,
            user_message,
        ]
        logger.info("Sending messages to OpenAI...")
        return self.client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "text"},
            tools=tools,
            temperature=1,
            tool_choice="required",
            parallel_tool_calls=True,
        )


class MockChatCompletion(ChatCompletion):
    """Mock OpenAI chat completion."""

    choices: list[Choice]

    def __init__(self, content: str) -> None:
        """Initialize the mock chat completion.

        Args:
            content: The content of the mock chat completion.
        """
        unix_timestamp = int(time.time())
        choices = [
            Choice(
                finish_reason="stop",
                index=0,
                message=ChatCompletionMessage(
                    content=content, role="assistant"
                ),
            )
        ]
        super().__init__(
            choices=choices,
            id="mock_id",
            model="mock_model",
            object="chat.completion",
            created=unix_timestamp,
            usage=CompletionUsage(
                prompt_tokens=101, completion_tokens=102, total_tokens=203
            ),
        )
