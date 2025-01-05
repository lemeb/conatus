"""Interface with OpenAI's API."""

import shutil
import sys
import time
from typing import (
    TYPE_CHECKING,
    Literal,
    NotRequired,
    cast,
    overload,
    override,
)

if TYPE_CHECKING:
    from openai._streaming import Stream
    from openai.types.chat.chat_completion_chunk import ChatCompletionChunk

from openai import OpenAI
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
from openai.types.chat.chat_completion_stream_options_param import (
    ChatCompletionStreamOptionsParam,
)
from openai.types.chat.chat_completion_tool_choice_option_param import (
    ChatCompletionToolChoiceOptionParam,
)
from openai.types.chat.chat_completion_tool_param import (
    ChatCompletionToolParam,
)
from openai.types.chat.chat_completion_user_message_param import (
    ChatCompletionUserMessageParam,
)
from openai.types.chat.completion_create_params import (
    ResponseFormat,
)
from openai.types.completion_usage import CompletionUsage
from openai.types.shared_params.function_definition import (
    FunctionDefinition,
)

from conatus.actions.utils.type_hint_handling import ParamType
from conatus.agents.models.base import BaseAIModel, ModelDefaults
from conatus.agents.models.open_ai_addable_types import AddableCompletion
from conatus.agents.prompt import (
    DEVELOPER_MESSAGE,
    AIPrompt,
    AIPromptWithToolSchemas,
)
from conatus.utils.logger import logger
from conatus.utils.printshop import grey

DEFAULT_OPENAI_MODEL = "gpt-4o"


class OpenAIDefaults(ModelDefaults):
    """Default arguments for the OpenAI API call.

    We're only showing some of the available arguments; if you need more, you
    can always add them after instantiation.

    This class is a `TypedDict` so as to properly differentiate between an
    argument set to None and an argument not being present.
    """

    parallel_tool_calls: NotRequired[bool]
    """Whether to make tool calls in parallel or not."""

    response_format: NotRequired[ResponseFormat]
    """The response format for the model."""

    stream_options: NotRequired[ChatCompletionStreamOptionsParam]
    """The stream options for the model."""

    tool_choice: NotRequired[ChatCompletionToolChoiceOptionParam]
    """The tool choice for the model:

    Can be either one of the following strings:
        - `'auto'`: Automatically choose the tool.
        - `'none'`: Do not use any tool.
        - `'required'`: Require a tool to be used.

    Or a dictionary looking like this:
    `{"type": "function", "function": {"name": "my_function"}}`
    """


class OpenAIArguments(OpenAIDefaults):
    """Arguments for the OpenAI API call."""

    messages: list[ChatCompletionMessageParam]
    tools: NotRequired[list[ChatCompletionToolParam]]


class OpenAIModel(BaseAIModel):
    """OpenAI model.

    This class, which is a wrapper around the OpenAI API, is meant to be
    replicated for every **configuration** of the OpenAI API. This means that
    if you want to use different models, you should create a new instance of
    this class for each model.

    Nevertheless, you __can__ use the same instance and call the API with
    different configurations, by passing additional arguments to the `call`
    method:

    ```python
    from conatus.agents.models.open_ai import OpenAIModel

    # We create a new instance of the OpenAI model (with mock responses,
    # so don't just copy-paste this code)
    # Here we set the `temperature` to 0.5
    model = OpenAIModel(
        temperature=0.5,
        use_mock=True,
    )

    response1 = model.call("Hello, how are you?")
    # You can also pass additional arguments to the `call` method
    response2 = model.call("Hello, how are you?", temperature=0.7)
    ```
    """

    # Inherited attributes

    api_key: str | None
    """The API key for the model."""

    api_key_env_variable: str = "OPENAI_API_KEY"
    """The environment variable that contains the API key."""

    client: OpenAI
    """The OpenAI client."""

    model_defaults: ModelDefaults
    """The default arguments to pass when calling the model."""

    name: str
    """The name of the OpenAI model."""

    stdout_mode: Literal["normal", "preview", "silent"] = "normal"
    """The mode to use for the standard output."""

    use_mock: bool = False
    """Whether to use a mock client."""

    # Specific attributes

    supports_images: bool = True
    """Whether the model supports images."""

    _lines_to_clear: int = 3
    """The number of lines to clear when previewing responses."""

    def __init__(
        self,
        model: str = DEFAULT_OPENAI_MODEL,
        *,
        api_key: str | None = None,
        client: OpenAI | None = None,
        use_mock: bool = False,
        **additional_kwargs: ParamType,
    ) -> None:
        """Initialize the OpenAI model client.

        Args:
            model: The model to use.
            api_key: The API key to use. If not provided, it will be read from
                the `OPENAI_API_KEY` environment variable.
            client: The client to use. If not provided, a new client will be
                created.
            use_mock: Whether to use a mock client.
            additional_kwargs: Additional keyword arguments to pass to them
                OpenAI API. They will be merged with the default model
                arguments.
        """
        logger.info("Initializing OpenAI model: %s", model)
        if use_mock:
            api_key = "fake"
            stream = False
        else:
            api_key = api_key or self.get_api_key()
            stream = bool(additional_kwargs.get("stream"))
        client = client or OpenAI(api_key=api_key if not use_mock else None)
        stdout_mode = additional_kwargs.pop("stdout_mode", self.stdout_mode)
        normalized_stdout_mode: Literal["normal", "preview", "silent"] = (
            cast("Literal['normal', 'preview', 'silent']", stdout_mode)
            if stdout_mode in {"normal", "preview", "silent"}
            else "normal"
        )
        super().__init__(
            model=model,
            api_key=client.api_key,
            api_key_env_variable=self.api_key_env_variable,
            client=client,
            stdout_mode=normalized_stdout_mode,
            use_mock=use_mock,
            stream=stream,
            **additional_kwargs,
        )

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

    def _process_stream_response(
        self,
        response_stream: "Stream[ChatCompletionChunk]",
        stdout_mode: Literal["normal", "preview", "silent"],
    ) -> ChatCompletion:
        """Process the stream response.

        Args:
            response_stream: The stream response.
            stdout_mode: The mode to use for the standard output.

        Returns:
            ChatCompletion: The processed response.
        """
        response = AddableCompletion.from_completion_chunk(
            next(response_stream)
        )
        terminal_width = 0

        # Initial message
        match stdout_mode:
            case "preview":
                terminal_width = shutil.get_terminal_size().columns
            case "normal":
                terminal_width = shutil.get_terminal_size().columns
                _ = sys.stdout.write(
                    grey("The AI is responding, hang tight...") + "\r"
                )
            case "silent":
                pass

        for i, chunk in enumerate(response_stream):
            response += chunk
            if stdout_mode == "preview":
                self._write_preview_response(response, i, terminal_width)

        # Clean up the preview response
        if stdout_mode == "preview":
            self._clean_preview_response(terminal_width)
        else:
            _ = sys.stdout.write("\r")
            self._lines_to_clear = 2
            self._clean_preview_response(terminal_width)
        return response

    @overload
    def call(
        self,
        prompt: AIPrompt | str,
        *,
        include_actions: Literal[False],
        stdout_mode: Literal["normal", "preview", "silent"] = "normal",
        stream: bool | None = None,
        **additional_kwargs: ParamType,
    ) -> tuple[list[ChatCompletionMessageParam], ChatCompletion]: ...

    @overload
    def call(
        self,
        prompt: AIPromptWithToolSchemas,
        *,
        include_actions: Literal[True],
        stdout_mode: Literal["normal", "preview", "silent"] = "normal",
        stream: bool | None = None,
        **additional_kwargs: ParamType,
    ) -> tuple[list[ChatCompletionMessageParam], ChatCompletion]: ...

    @override
    def call(
        self,
        prompt: AIPrompt | str,
        *,
        include_actions: bool = False,
        stdout_mode: Literal["normal", "preview", "silent"] = "normal",
        stream: bool | None = None,
        **additional_kwargs: ParamType,
    ) -> tuple[list[ChatCompletionMessageParam], ChatCompletion]:
        """Simple call to the OpenAI API.

        This assumes that the prompt is already formatted.

        Args:
            prompt: The prompt to send to the OpenAI API. If you pass a string,
                it will be converted automatically.
            include_actions: Whether to include tools in the call.
            stdout_mode: The mode to use for the standard output:
                - `'normal'`: Notify the user that we're waiting for a response,
                    and then that we're receiving the response.
                - `'preview'`: Preview the response with a fancy output that
                    updates as the response is received. Only works if the
                    response is a stream. If `preview` is set and the response
                    is not a stream, it will default to `'normal'`.
                - `'silent'`: Do not print anything to the standard output.
            stream: Whether to use the stream API. If `None`, it will be
                determined by `self.openai_arguments`.
            additional_kwargs: Additional keyword arguments to pass to the
                OpenAI API. They will be merged with the default arguments.

        Returns:
            (list[ChatCompletionMessageParam]): The messages sent to the LLM.
            (ChatCompletion): The response from the LLM.

        Raises:
            ValueError: If the prompt does not have actions to include in the
                call, but `include_actions` is set to `True`.
        """
        response: ChatCompletion

        # Merge the default arguments with the additional arguments
        kwargs: OpenAIArguments = self.model_defaults.copy()  # type: ignore[assignment] # pyright: ignore[reportAssignmentType]
        for key, value in additional_kwargs.items():
            kwargs[key] = value  # type: ignore[literal-required]
        if stream is not None:
            kwargs["stream"] = stream

        if isinstance(prompt, str):
            prompt = AIPrompt(
                messages=[
                    ChatCompletionUserMessageParam(content=prompt, role="user")
                ]
            )
        kwargs["messages"] = prompt.messages
        if include_actions:
            if isinstance(prompt, AIPromptWithToolSchemas):
                kwargs["tools"] = [
                    {
                        "function": tool_schema,
                        "type": "function",
                    }
                    for tool_schema in prompt.tools_schemas
                ]
            else:
                msg = (
                    "The prompt does not have actions to include in the call, "
                    "but `include_actions` is set to `True`."
                )
                raise ValueError(msg)

        # Initial logging before calling the API
        logger.debug("Calling OpenAI API with prompt: %s", prompt)
        do_stream = kwargs.get("stream", False)
        if stdout_mode != "silent":
            _ = sys.stdout.write(
                grey("Waiting for response...") + ("\r" if do_stream else "")
            )
            _ = sys.stdout.flush()

        if do_stream is True:
            response_stream = cast(
                "Stream[ChatCompletionChunk]",
                self.client.chat.completions.create(**kwargs),
            )
            response = self._process_stream_response(
                response_stream, stdout_mode
            )
        else:
            response = (
                cast(
                    "ChatCompletion",
                    self.client.chat.completions.create(**kwargs),
                )
                if not self.use_mock
                else MockChatCompletion("hi, how are you?")
            )

        return prompt.messages, response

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

        Pro tip: To debug, use `time.sleep(1)` to see how the preview response
        is updated.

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
        """Clean the preview response.

        Pro tip: To debug, use `time.sleep(1)` to see how the preview response
        is updated.

        Args:
            terminal_width: The width of the terminal.
        """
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
        prompt: AIPrompt,
        tools: list[FunctionDefinition],
    ) -> tuple[list[ChatCompletionMessageParam], ChatCompletion]:
        """Call the OpenAI API for one step.

        Args:
            prompt: The prompt to send to the OpenAI API.
            tools: The tools to use.

        Returns:
            (list[ChatCompletionMessageParam]): The messages sent to the LLM.
            (ChatCompletion): The response from the LLM.
        """
        return self.call(
            prompt=AIPromptWithToolSchemas(
                messages=prompt.messages,
                tools_schemas=tools,
                developer_message=ChatCompletionDeveloperMessageParam(
                    content=DEVELOPER_MESSAGE,
                    role="developer",
                ),
            ),
            include_actions=True,
            stdout_mode="normal",
            tools=tools,
            response_format={"type": "text"},
            temperature=1,
            tool_choice="auto",
            parallel_tool_calls=True,
            stream=True,
            stream_options={"include_usage": True},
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
