"""Interface with OpenAI's API."""

import os
import shutil
import sys
import time
from typing import Literal, overload

from openai.types.chat.chat_completion import ChatCompletion, Choice
from openai.types.chat.chat_completion_developer_message_param import (
    ChatCompletionDeveloperMessageParam,
)
from openai.types.chat.chat_completion_message import ChatCompletionMessage
from openai.types.chat.chat_completion_message_param import (
    ChatCompletionMessageParam,
)
from openai.types.chat.chat_completion_message_tool_call import (
    ChatCompletionMessageToolCall,
)
from openai.types.chat.chat_completion_tool_param import ChatCompletionToolParam
from openai.types.chat.chat_completion_user_message_param import (
    ChatCompletionUserMessageParam,
)
from openai.types.completion_usage import CompletionUsage

from conatus.agents.models.open_ai_addable_types import AddableCompletion
from conatus.agents.prompt import DEVELOPER_MESSAGE, Prompt
from conatus.utils.errors import OpenAIAPIKeyMissingError
from conatus.utils.logger import logger
from conatus.utils.printshop import grey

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
    """The name of the model."""

    supports_images: bool = True
    """Whether the model supports images."""

    client: OpenAI
    """The OpenAI client."""

    use_mock: bool = False
    """Whether to use a mock client. (For testing)"""

    _lines_to_clear: int = 3
    """The number of lines to clear when previewing responses."""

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

    @staticmethod
    def _pretty_print_tool_calls(
        tool_calls: list[ChatCompletionMessageToolCall] | None,
    ) -> str:
        """Pretty print the tool calls.

        Args:
            tool_calls: The tool calls to pretty print.

        Returns:
            str: The pretty printed tool calls.
        """
        tool_calls_str = ""
        if not tool_calls:
            return tool_calls_str
        for tool_call in tool_calls:
            tool_calls_str += (
                f"{tool_call.function.name}({tool_call.function.arguments})"
            )
        return tool_calls_str

    def _write_preview_response(
        self, response: ChatCompletion, i: int, terminal_width: int
    ) -> None:
        """Write the preview response.

        Args:
            response: The response to write.
            i: The index of the response.
            terminal_width: The width of the terminal.
        """
        max_len = terminal_width - 15
        # Prepare content
        message_content = (response.choices[0].message.content or " ").replace(
            "\n", "\\n"
        )
        # Split message_content every `max_len` characters
        message_content_lines = [
            message_content[i : i + max_len]
            for i in range(0, len(message_content), max_len)
        ]
        new_lines_to_clear = 3 + len(message_content_lines) - 1
        pp_tool_calls = self._pretty_print_tool_calls(
            response.choices[0].message.tool_calls
        ).replace("\n", " ")[:max_len]
        total_tokens = getattr(response.usage, "total_tokens", 0)

        # Move the cursor up
        if i > 0:
            _ = sys.stdout.write(f"\033[{self._lines_to_clear}A")
            for _ in range(new_lines_to_clear):
                _ = sys.stdout.write(" " * terminal_width + "\n")
            _ = sys.stdout.write(f"\033[{new_lines_to_clear}A")
        else:
            _ = sys.stdout.write("\033[1A")  # move cursor up 1 line]

        # Write content
        _ = sys.stdout.write(" " * terminal_width + "\r")  # clear line 1
        _ = sys.stdout.write(grey(f"Message: {message_content_lines[0]}\n"))
        for j in range(1, len(message_content_lines)):
            _ = sys.stdout.write(" " * terminal_width + "\r")
            _ = sys.stdout.write(grey(f"         {message_content_lines[j]}\n"))

        _ = sys.stdout.write(" " * terminal_width + "\r")  # clear line 2
        _ = sys.stdout.write(grey(f"Tool calls: {pp_tool_calls}\n"))

        _ = sys.stdout.write(" " * terminal_width + "\r")  # clear line 3
        _ = sys.stdout.write(grey(f"Total tokens: {total_tokens}"))

        _ = sys.stdout.flush()
        self._lines_to_clear = new_lines_to_clear

    def _clean_preview_response(self, terminal_width: int) -> None:
        # Move cursor up
        _ = sys.stdout.write(f"\033[{self._lines_to_clear - 1}A\r")

        # Clear the lines
        for i in range(self._lines_to_clear):
            _ = sys.stdout.write(" " * terminal_width + "\n" + "\r"), i

        # Move cursor up again
        _ = sys.stdout.write(f"\033[{self._lines_to_clear}A")
        _ = sys.stdout.flush()

    def call_one_step(
        self,
        prompt: Prompt,
        tools: list[ChatCompletionToolParam],
        *,
        beta_preview_response: bool = True,
    ) -> tuple[list[ChatCompletionMessageParam], ChatCompletion]:
        """Call the OpenAI API for one step.

        Args:
            prompt: The prompt to send to the OpenAI API.
            tools: The tools to use.
            beta_preview_response: Whether to preview the response. This is a
                beta feature, and may not work as expected.

        Returns:
            (list[ChatCompletionMessageParam]): The messages sent to the LLM.
            (ChatCompletion): The response from the LLM.
        """
        terminal_width = shutil.get_terminal_size().columns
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
        _ = sys.stdout.write(grey("Waiting for response...") + "\r")
        _ = sys.stdout.flush()
        response_stream = self.client.chat.completions.create(
            model=model,
            messages=messages,
            response_format={"type": "text"},
            tools=tools,
            temperature=1,
            tool_choice="auto",
            parallel_tool_calls=True,
            stream=True,
            stream_options={"include_usage": True},
        )
        if not beta_preview_response:
            _ = sys.stdout.write(
                grey("The AI is responding, hang tight...") + "\r"
            )
        else:
            self._lines_to_clear = 3
        response = AddableCompletion.from_completion_chunk(
            next(response_stream)
        )
        for i, chunk in enumerate(response_stream):
            response += chunk
            if beta_preview_response:
                self._write_preview_response(response, i, terminal_width)

        if beta_preview_response:
            self._clean_preview_response(terminal_width)
        else:
            _ = sys.stdout.write(" " * terminal_width + "\r")
            _ = sys.stdout.flush()
        return messages, response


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
