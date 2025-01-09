"""Base classes for all AI models."""

import os
import shutil
import sys
from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass
from typing import (
    Generic,
    Literal,
    Self,
    TypeVar,
    cast,
    overload,
    override,
)

from conatus.actions.utils.type_hint_handling import ParamType
from conatus.models.messages import (
    AIMessage,
    AIPrompt,
    AIResponse,
    AIToolSpecification,
    AssistantAIMessageContentTextPart,
    IncompleteAIResponse,
    IncompleteAssistantAIMessageContentToolCallPart,
)
from conatus.utils.errors import OpenAIAPIKeyMissingError
from conatus.utils.logger import logger
from conatus.utils.printshop import grey


class NotGiven:
    """A sentinel object to represent a missing argument."""

    def __bool__(self) -> Literal[False]:
        """Return False."""
        return False

    @override
    def __repr__(self) -> str:
        """Return the string representation of the sentinel object."""
        return "NOT_GIVEN"


V = TypeVar("V")

OptionalArg = V | NotGiven  # type: ignore[misc]
"""Optional argument type.

This is a type that can be either a value or the [`NotGiven`
][conatus.models.base.NotGiven] sentinel object.
"""


CTUS_NOT_GIVEN = NotGiven()
"""Not given sentinel object, specific to our project."""

S = TypeVar("S")
"""Specification type.

This is a dictionary that matches the arguments expected by the provider.
"""

SimpleDict = dict[str, str | int | float | bool]
"""Simple dictionary type."""


@dataclass
class ModelConfig:
    """The configuration for a given model.

    We're only showing some of the available arguments; if you need more, you
    can always add them after instantiation. Or, even better, you can subclass
    this class and add them there. See the [`OpenAIModelConfig`
    ][conatus.models.open_ai.OpenAIModelConfig] implementation for an example.

    One method that might be useful is [`to_kwargs`
    ][conatus.models.base.ModelConfig.to_kwargs], which returns a dictionary
    of the configuration. In that method, you can provide a specification,
    which is a [`TypedDict`][typing.TypedDict] that matches some of the
    arguments expected by the provider, as well as a not_given_sentinel,
    which is an object that is used to represent a missing argument. See the
    [`OpenAIModel`][conatus.models.open_ai.OpenAIModel] implementation for
    an example.
    """

    model_name: OptionalArg[str] = CTUS_NOT_GIVEN  # type: ignore[valid-type]
    """The name of the model to use."""

    max_tokens: OptionalArg[int] = CTUS_NOT_GIVEN  # type: ignore[valid-type]
    """The maximum number of tokens to generate."""

    stream: OptionalArg[bool] = CTUS_NOT_GIVEN  # type: ignore[valid-type]
    """Whether to stream the response or not."""

    temperature: OptionalArg[float] = CTUS_NOT_GIVEN  # type: ignore[valid-type]
    """The temperature for the model."""

    use_mock: bool = False
    """Whether to use a mock client or not.

    This is useful for testing purposes.
    """

    stdout_mode: Literal["normal", "preview", "silent"] = "normal"
    """The mode to use for the standard output.

    - `'normal'`: Notify the user that we're waiting for a response, and then
        that we're receiving the response.

    - `'preview'`: Preview the response with a fancy output that updates as them
        response is received. Only works if the response is a stream. If
       `preview` is set and the response is not a stream, it will default
        to `'normal'`.

    - `'silent'`: Do not print anything to the standard output.
    """

    @overload
    def to_kwargs(
        self,
        specification: None = None,
        not_given_sentinel: object = CTUS_NOT_GIVEN,
    ) -> SimpleDict: ...

    @overload
    def to_kwargs(
        self,
        specification: type[S],
        not_given_sentinel: object = CTUS_NOT_GIVEN,
    ) -> S: ...

    def to_kwargs(
        self,
        specification: type[S] | None = None,
        not_given_sentinel: object = CTUS_NOT_GIVEN,
    ) -> SimpleDict | S:
        """Return the configuration as a dictionary.

        The user can provide a specification, which is a dictionary that
        matches the arguments expected by the provider. If the user provides a
        specification, the method will return the configuration as a dictionary.

        The user can also provide a not_given_sentinel, which is an object
        that is used to represent a missing argument. If we encounter this
        sentinel object, we will not include it in the returned dictionary.

        If this confusing to you, look at the [`OpenAIModel`
        ][conatus.models.open_ai.OpenAIModel] implementation.

        This is useful for passing the configuration to the model.

        Args:
            specification: The specification to use. This should be a
                [`TypedDict`][typing.TypedDict]; if it's not, the method will
                throw a `TypeError`.
            not_given_sentinel: The sentinel object to use.

        Returns:
            The configuration as a dictionary.

        Raises:
            TypeError: If the specification is not a [`TypedDict`
                ][typing.TypedDict].
        """
        keys: list[str]
        if specification is not None:
            optional_keys = getattr(specification, "__optional_keys__", None)
            required_keys = getattr(specification, "__required_keys__", None)
            if optional_keys is None or required_keys is None:
                msg = "The specification must be a TypedDict."
                raise TypeError(msg)
            keys = [
                *(cast("frozenset[str]", required_keys)),
                *(cast("frozenset[str]", optional_keys)),
            ]
        else:
            keys = list(self.__dict__.keys())
        return {
            k: cast("str | int | float | bool", v)
            for k, v in self.__dict__.items()  # pyright: ignore[reportAny]
            if v is not not_given_sentinel and k in keys
        }

    @classmethod
    def from_dict(cls, config: SimpleDict) -> Self:
        """Create a new instance from a dictionary.

        Args:
            config: The configuration as a dictionary.

        Returns:
            The new instance.
        """
        return cls(**config)  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]


class AIModelPrintingMixin:
    """Mixin for printing messages during the AI model call.

    This class is **not** meant to display the final response to the user,
    but just to serve as an indicator of what is going on. After the AI model
    call, the terminal is cleaned up.
    """

    stdout_mode: Literal["silent", "preview", "normal"]
    """The mode for printing the messages."""

    model_name: str
    """The name of the model."""

    prompt: AIPrompt
    """The prompt to send to the AI model."""

    terminal_width: int
    """The width of the terminal."""

    lines_to_clear: int
    """The number of lines to clear after printing the message.

    This number might increase over time if the message gets long.
    """

    i: int
    """The index of the response."""

    def __init__(
        self,
        config: ModelConfig,
        prompt: AIPrompt,
    ) -> None:
        """Initialize the printing mixin.

        Args:
            config: The configuration for the model.
            prompt: The prompt to send to the AI model.
        """
        self.stdout_mode = config.stdout_mode
        if isinstance(config.model_name, str):
            self.model_name = config.model_name
        else:
            self.model_name = "model"
        self.prompt = prompt
        self.terminal_width = shutil.get_terminal_size().columns
        self.lines_to_clear = 1
        self.i = 0

    @staticmethod
    def _stdout_write(text: str, *, flush: bool = False) -> None:
        """Write to the standard output.

        We do this to make the code less awkward looking and more type-checker
        friendly (i.e. we don't need to ignore the `Any` type, and we don't
        need to pretend that `sys.stdout.write` returns anything).

        Args:
            text: The text to write.
            flush: Whether to flush the standard output.
        """
        _ = sys.stdout.write(text)
        if flush:
            _ = sys.stdout.flush()

    @staticmethod
    def _stdout_flush() -> None:
        """Flush the standard output."""
        _ = sys.stdout.flush()

    def print_before_sending(self) -> None:
        """Print a user-facing message before the AI model call."""
        if self.stdout_mode != "silent":
            self._stdout_write(
                grey(f"Waiting for response from {self.model_name}...")
                + ("\r" if self.stdout_mode == "preview" else ""),
                flush=True,
            )

    def _clean_preview_response(self) -> None:
        """Clean the preview response.

        Pro tip: To debug, use `time.sleep(1)` to see how the preview response
        is updated.

        Args:
            terminal_width: The width of the terminal.
        """
        # Move cursor up by `self.lines_to_clear - 1` lines
        # We do this in a loop instead of a single call to `sys.stdout.write`
        # because there '\033[0A' is equivalent to '\033[1A', even though
        # there's a difference to us.
        for _ in range(self.lines_to_clear - 1):
            self._stdout_write("\033[0A")
        # This is important because otherwise you run of the risk of
        # only cleaning a horizontal part of the terminal.
        # Clear the lines
        for _ in range(self.lines_to_clear):
            self._stdout_write(" " * self.terminal_width + "\n" + "\r")

        # Move cursor up again
        for _ in range(self.lines_to_clear):
            self._stdout_write("\033[0A")

        self._stdout_flush()

    def clean_after_receiving(self) -> None:
        """Clean the terminal after the AI model call."""
        if self.stdout_mode != "silent":
            self._clean_preview_response()

    @staticmethod
    def _pretty_print_tool_calls(
        tool_call_content_parts: list[
            IncompleteAssistantAIMessageContentToolCallPart
        ]
        | None,
    ) -> str:
        """Pretty print the tool calls.

        Args:
            tool_call_content_parts: The tool call content parts
                from which to get the tool calls.

        Returns:
            str: The pretty printed tool calls.
        """
        tool_calls_str = ""
        if not tool_call_content_parts:
            return tool_calls_str
        # We add a little ellipsis if it's not the last tool call
        # because we don't know yet what the arguments of the tool call are
        for i, tool_call_content_part in enumerate(tool_call_content_parts):
            tool_call = tool_call_content_part.tool_call
            tool_calls_str += (
                f"{tool_call.name}({tool_call.returned_arguments}"
            ) + ("..." if i == len(tool_call_content_parts) - 1 else ")")
        return tool_calls_str

    def write_preview_response(
        self,
        response: IncompleteAIResponse,
    ) -> None:
        """Write the preview response.

        This method handles real-time updating of the AI model's response,
        showing:

            - The current message content
            - Any tool/function calls
            - Token usage statistics

        The display is updated in-place using ANSI escape sequences for smooth
        updates. We also calcualte the number of lines to clear after writing
        the new content, as well as the current terminal width.

        Example Output:

        ```
        Message: I think the best approach would be...
        Tool calls: search_database({"query": "user preferences"})
        Total tokens: 147
        ```

        Pro tip: To debug, use `time.sleep(1)` to see how the preview response
        is updated.

        Args:
            response: The current incomplete response from the AI model.
        """
        self.i += 1

        if self.stdout_mode == "silent":
            return
        if self.stdout_mode == "normal":
            self._stdout_write(
                grey(
                    "\rThe AI is responding, hang tight... "
                    f"(We have received {self.i} chunks so far)"
                ),
                flush=True,
            )
            self.lines_to_clear = 2
            return

        max_len = self.terminal_width - 15
        # Prepare content
        message_content = (response.message_received.all_text or " ").replace(
            "\n", "\\n"
        )

        # Split message_content every `max_len` characters, or until a newline
        # is encountered.
        message_content_lines: list[str] = []
        pointer = 0
        while True:
            max_pos_to_read = min(pointer + max_len, len(message_content))
            next_newline_pos = message_content.find("\\n", pointer)
            # If there is no newline just yet, or if there is no newline at all,
            # just take the first `max_len` characters.
            if next_newline_pos > max_pos_to_read or next_newline_pos == -1:
                chunk = message_content[pointer:max_pos_to_read]
                pointer = max_pos_to_read
            # Otherwise, we take until the newline, and then we move the pointer
            # to the character after the newline (which means incrementing by
            # 2).
            else:
                chunk = message_content[pointer:next_newline_pos]
                pointer = next_newline_pos + 2

            message_content_lines.append(chunk)
            if pointer >= len(message_content):
                break

        new_lines_to_clear = 3 + len(message_content_lines) - 1
        pp_tool_calls = self._pretty_print_tool_calls(
            response.message_received.tool_call_content_parts
        ).replace("\n", " ")[:max_len]
        total_tokens = getattr(response.usage, "total_tokens", 0)

        # Move the cursor up
        if self.i > 1:
            self._stdout_write(f"\033[{self.lines_to_clear - 1}A\r")
            for _ in range(new_lines_to_clear):
                self._stdout_write(" " * self.terminal_width + "\n")
            self._stdout_write(f"\033[{new_lines_to_clear}A")
        else:
            self._stdout_write("\r")  # move cursor up 1 line

        # Write content
        self._stdout_write(" " * self.terminal_width + "\r")  # clear line 1
        self._stdout_write(grey(f"Message: {message_content_lines[0]}\n"))
        for j in range(1, len(message_content_lines)):
            self._stdout_write(" " * self.terminal_width + "\r")
            self._stdout_write(grey(f"         {message_content_lines[j]}\n"))

        self._stdout_write(" " * self.terminal_width + "\r")  # clear line 2
        self._stdout_write(grey(f"Tool calls: {pp_tool_calls}\n"))

        self._stdout_write(" " * self.terminal_width + "\r")  # clear line 3
        self._stdout_write(grey(f"Total tokens: {total_tokens}"), flush=True)

        self.lines_to_clear = new_lines_to_clear


B = TypeVar("B", bound=ModelConfig)
"""The type variable for the model configuration."""

C = TypeVar("C")
"""The type variable for the client."""

M = TypeVar("M")
"""The type variable for the type of messages expected by the model.

For example, OpenAI's `chat.completions.create` function expects an
iterable of this type for its `messages` argument.
"""

T = TypeVar("T")
"""The type variable for the type of tools expected by the model.

For example, OpenAI's `chat.completions.create` function expects an
iterable of this type for its `tools` argument.
"""


class BaseAIModel(ABC, Generic[B, C, M, T]):
    """Base abstract class for all AI models.

    This class is a generic class that takes two type variables:

    - [`B`][conatus.models.base.B]: The type of the model configuration.
    - [`C`][conatus.models.base.C]: The type of the client.
    - [`M`][conatus.models.base.M]: The type of the messages expected by the
        model.
    - [`T`][conatus.models.base.T]: The type of the tools expected by the
        model.

    This class is meant to be a wrapper around a client for an AI model. In
    general, there should one instantiation of the class **per model
    configuration**.

    # The [`BaseAIModel`][conatus.models.base.BaseAIModel] 'contract'

    The [`BaseAIModel`][conatus.models.base.BaseAIModel] class is an abstract
    class that defines the interface for all AI models.

    ## One instantiation per model configuration

    As said before, there should be one instantiation of the class **per model
    configuration**. In multi-agent scenarios, you might have multiple
    instantiations of the class, but each one should be for a different model
    configuration.

    Therefore, you should design your classes so that instantiating a new model
    with a given configuration is really quick. For example, it's probably a bad
    idea to create a new client for every instance of the class.

    We provide the convenience method [`with_config`
    ][conatus.models.base.BaseAIModel.with_config] to help you create a new
    instance of the class with a given configuration, so that you don't have to
    set up the client again.

    ## Initialization

    The `__init__` method is already implemented, and offers a few features:

    * It automatically reconciles the configuration passed by the user with the
      default configuration (see below), which is obtained by calling the
      [`default_config`][conatus.models.base.BaseAIModel.default_config]
      method.

    * It initializes the client, either by using the client passed by the user,
      or by calling the [`default_client`
      ][conatus.models.base.BaseAIModel.default_client] method. That method,
      which needs to be implemented by subclasses, is responsible for creating
      the client. If your subclass implements the [`api_key_env_variable`
      ][conatus.models.base.BaseAIModel.api_key_env_variable] class attribute,
      the default `__init__` method will use the [`get_api_key`
      ][conatus.models.base.BaseAIModel.get_api_key] method to retrieve the
      API key from the environment variables.

    ## Configuration

    We expect the configuration to be of type [`ModelConfig`
    ][conatus.models.base.ModelConfig]. You should create a subclass to support
    your specific needs. This is one of the reasons why [`BaseAIModel`
    ][conatus.models.base.BaseAIModel] is a generic class; this way, you can be
    sure that if you add configuration arguments, you can retrieve them within
    the class without issues.

    From a user perspective:

    * The configuration might be passed either at `__init__` or at the [`call`
      ][conatus.models.base.BaseAIModel.call] method. In either case, you must
      try to honor its values. If they differ, the values passed at the
      [`call`][conatus.models.base.BaseAIModel.call] method will override the
      ones passed at the `__init__` method.

    * Users should be able to pass a dictionary to the [`call`
      ][conatus.models.base.BaseAIModel.call] method, and the values will be
      used to override the ones in the configuration. In fact, for the [`call`
      ][conatus.models.base.BaseAIModel.call] method, the user should generally
      pass a dictionary, lest they unintentionally re-establish default values.

    We provide a convenience method [`reconcile_config`
    ][conatus.models.base.BaseAIModel.reconcile_config] to help you reconcile
    the default configuration with the user-provided configuration.

    ### Mocks

    You can set the `use_mock` attribute to `True` to use a mock client. We
    try always to set it to `True` during testing. One mechanism to do this is
    to set the `ALWAYS_USE_MOCK` environment variable to `True`. You should
    try to honor this.

    ## The `call` methods

    Any subclass needs to implement four methods:

    - [`call`][conatus.models.base.BaseAIModel.call], for synchronous calls
    - [`acall`][conatus.models.base.BaseAIModel.acall], for asynchronous calls
    - [`call_stream`][conatus.models.base.BaseAIModel.call_stream], for
      synchronous streaming calls
    - [`acall_stream`][conatus.models.base.BaseAIModel.acall_stream], for
      asynchronous streaming calls

    All of these functions need to return an [`AIResponse`
    ][conatus.models.messages.AIResponse] object.

    The [`simple_call`][conatus.models.base.BaseAIModel.simple_call] method is
    a convenience method for the [`call`][conatus.models.base.BaseAIModel.call]
    method.

    ## Converting messages and tools to the AI model format

    The [`BaseAIModel`][conatus.models.base.BaseAIModel] class provides two
    methods to convert the messages and tools to the AI model format:

    - [`convert_messages_to_ai_model_format`
    ][conatus.models.base.BaseAIModel.convert_messages_to_ai_model_format]
    - [`convert_tools_to_ai_model_format`
    ][conatus.models.base.BaseAIModel.convert_tools_to_ai_model_format]

    These methods are meant to be overridden by subclasses.

    In turn, these methods are leveraged by the [`prepare_call_args`
    ][conatus.models.base.BaseAIModel.prepare_call_args] method. This method
    can be used as is, as long as you override the methods above.
    """

    config: B
    """The configuration for the AI model."""

    client: C
    """The client for the AI model."""

    api_key_env_variable: str
    """The environment variable that contains the API key."""

    def __init__(
        self,
        *,
        config: B | ModelConfig | SimpleDict | None = None,
        client: C | None = None,
        get_default_client_if_not_given: bool = True,
        api_key: str | None = None,
        **kwargs: ParamType,
    ) -> None:
        """Initialize the AI model.

        This method can be called by subclasses, but it is not mandatory.

        Args:
            config: The configuration for the AI model. This can be either a
                [`ModelConfig`][conatus.models.base.ModelConfig] object, or a
                dictionary.
            client: The client to use.
            get_default_client_if_not_given: Whether to initialize
                the default client if not provided. If you want to implement
                your own client setup logic, you should always set this to
                `False`.
            api_key: The API key to use. If not provided, it will be read from
                the [`self.api_key_env_variable`
                ][conatus.models.base.BaseAIModel.api_key_env_variable]
                environment variable.
            **kwargs: Additional keyword arguments.
        """
        self.config = self.reconcile_config(
            default_config=self.default_config(),
            user_provided_config=config,
        )
        if os.environ.get("ALWAYS_USE_MOCK", "false").lower() == "true":
            self.config.use_mock = True
            logger.info("Using mock client for %s", self.__class__.__name__)
        if get_default_client_if_not_given:  # pragma: no cover
            self.client = client or self.default_client(
                config=self.config,
                api_key=api_key or self.get_api_key(),
                **kwargs,
            )

    def reconcile_config(
        self,
        default_config: B,
        user_provided_config: B | ModelConfig | SimpleDict | None,
    ) -> B:
        """Reconcile the default configuration with the provided configuration.

        Args:
            default_config: The default configuration.
            user_provided_config: The user-provided configuration, which can
                be a [`ModelConfig`][conatus.models.base.ModelConfig] object
                or a dictionary.

        Returns:
            The reconciled configuration.
        """
        _ = self
        if user_provided_config is None:
            return default_config
        user_provided_config_as_dict = (
            user_provided_config.to_kwargs()
            if isinstance(user_provided_config, ModelConfig)
            else user_provided_config
        )
        for key, value in user_provided_config_as_dict.items():
            setattr(default_config, key, value)
        return default_config

    @abstractmethod
    def convert_messages_to_ai_model_format(
        self, messages: Iterable[AIMessage]
    ) -> Iterable[M]:  # pragma: no cover
        """Convert the messages to the AI model format.

        This method is meant to be overridden by subclasses.

        Args:
            messages: The messages to convert.

        Returns:
            The converted messages.
        """
        _ = (self, messages)
        raise NotImplementedError

    @abstractmethod
    def convert_tools_to_ai_model_format(
        self, tools: Iterable[AIToolSpecification] | None
    ) -> Iterable[T] | None:  # pragma: no cover
        """Convert the tools to the AI model format.

        This method is meant to be overridden by subclasses.

        Args:
            tools: The tools to convert.

        Returns:
            The converted tools.
        """
        _ = (self, tools)
        raise NotImplementedError

    def prepare_call_args(
        self,
        prompt: AIPrompt,
        user_provided_config: B | ModelConfig | SimpleDict | None = None,
    ) -> tuple[
        B,
        Iterable[M],
        Iterable[T] | None,
    ]:
        """Prepare the arguments for the call to the AI model.

        This method can be used as is, as long as you override the methods
        [`convert_messages_to_ai_model_format`
        ][conatus.models.base.BaseAIModel.convert_messages_to_ai_model_format]
        and [`convert_tools_to_ai_model_format`
        ][conatus.models.base.BaseAIModel.convert_tools_to_ai_model_format].

        If the user provides a dictionary, we ensure that the values of
        [`self.config`][conatus.models.base.BaseAIModel.config] are always
        honored, and that only the values provided by the user are used.

        Args:
            prompt: The prompt to send to the AI model.
            user_provided_config: The configuration for the AI model.

        Returns:
            The configuration, messages, and tools.
        """
        if isinstance(user_provided_config, dict):
            user_provided_config = type(self.config).from_dict(
                self.config.to_kwargs() | user_provided_config
            )
        config = self.reconcile_config(self.config, user_provided_config)
        messages = self.convert_messages_to_ai_model_format(prompt.messages)
        tools = self.convert_tools_to_ai_model_format(prompt.tools)
        return config, messages, tools

    @abstractmethod
    def call(
        self,
        prompt: AIPrompt,
        config: B | ModelConfig | SimpleDict | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Standardized call to the AI model.

        The input is a [`AIPrompt`][conatus.models.messages.AIPrompt] object,
        and the output is a [`AIResponse`][conatus.models.messages.AIResponse]
        object. We use these standardized inputs and outputs to make it easier
        to swap between AI models.

        If you want to implement this method, you should read carefully the
        [`AIPrompt`][conatus.models.messages.AIPrompt] and
        [`AIResponse`][conatus.models.messages.AIResponse] classes, because
        you will have to create the mapping between the custom data structures
        of the AI provider to the standardized data structures.

        Args:
            prompt: The prompt to send to the AI model.
            config: The configuration for the AI model. Passing a dictionary
                is recommended, so that users don't unintentionally re-establish
                default values.
            printing_mixin_cls: The class to use for printing.
            **kwargs: Additional keyword arguments.

        Returns:
            The response from the AI model.
        """
        raise NotImplementedError  # pragma: no cover

    @abstractmethod
    async def acall(
        self,
        prompt: AIPrompt,
        config: B | ModelConfig | SimpleDict | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse:  # pragma: no cover
        """Call the AI model asynchronously.

        See [`call`][conatus.models.base.BaseAIModel.call] for more details.

        Args:
            prompt: The prompt to send to the AI model.
            config: The configuration for the AI model.
            printing_mixin_cls: The class to use for printing.
            **kwargs: Additional keyword arguments.

        Returns:
            The response from the AI model.
        """
        raise NotImplementedError

    @abstractmethod
    def call_stream(
        self,
        prompt: AIPrompt,
        config: B | ModelConfig | SimpleDict | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse:
        """Call the AI model and stream the response.

        This method is meant to be overridden by subclasses.

        Args:
            prompt: The prompt to send to the AI model.
            config: The configuration for the AI model.
            printing_mixin_cls: The class to use for printing.
            **kwargs: Additional keyword arguments.

        Returns:
            The response from the AI model.
        """
        raise NotImplementedError  # pragma: no cover

    @abstractmethod
    async def acall_stream(
        self,
        prompt: AIPrompt,
        config: B | ModelConfig | SimpleDict | None = None,
        *,
        printing_mixin_cls: type[AIModelPrintingMixin] = AIModelPrintingMixin,
        **kwargs: ParamType,
    ) -> AIResponse:  # pragma: no cover
        """Call the AI model and stream the response.

        This method is meant to be overridden by subclasses.

        Args:
            prompt: The prompt to send to the AI model.
            config: The configuration for the AI model.
            printing_mixin_cls: The class to use for printing.
            **kwargs: Additional keyword arguments.

        Returns:
            The response from the AI model.
        """
        raise NotImplementedError  # pragma: no cover

    def simple_call(
        self,
        prompt: str,
        config: B | ModelConfig | SimpleDict | None = None,
    ) -> str:
        """Simple call to the AI model.

        This is a convenience method for the `call` method.

        ```python
        from conatus.models import OpenAIModel

        model = OpenAIModel()
        q = "Which US state has never recorded temperatures below 0°F?"
        response = model.simple_call(q)
        # > That would be Hawaii.
        ```

        Args:
            prompt: The prompt to send to the AI model.
            config: The configuration for the AI model. Passing a dictionary
                is recommended, so that users don't unintentionally re-establish
                default values.

        Returns:
            The response from the AI model.
        """
        ai_response = self.call(
            prompt=AIPrompt.from_str(prompt),
            config=config,
        )
        response_string = ""
        for content_part in ai_response.message_received.content:
            if isinstance(content_part, AssistantAIMessageContentTextPart):
                response_string += content_part.text
        return response_string

    def default_config(self) -> B:  # pragma: no cover
        """Return the default configuration for the model.

        This method is meant to be overridden by subclasses, but it is not
        mandatory; this is just a useful function for `__init__`.

        This is also an alternative to hard-coding the configuration in the
        class definition, which is generally frowned upon because a dictionary
        is a mutable object.
        """
        _ = self
        return cast("B", ModelConfig())

    def default_client(
        self, config: B, **kwargs: ParamType
    ) -> C:  # pragma: no cover
        """Return the default client for the model.

        This is a convenience method for `__init__`.

        Args:
            config: The configuration for the model.
            **kwargs: Additional keyword arguments.

        Returns:
            The default client for the model.
        """
        _ = (self, config, kwargs)
        raise NotImplementedError

    def with_config(self, config: B) -> Self:
        """Return a new instance of the model with the given configuration.

        This is useful for quickly creating a new model without having to
        instantiate a new client.

        Args:
            config: The configuration to use for the new model.

        Returns:
            A new instance of the model with the given configuration.
        """
        return self.__class__(config=config, client=self.client)

    def get_api_key(self) -> str:
        """Get the API key for the model.

        This function should be implemented to retrieve environment variables.

        Returns:
            The API key.

        Raises:
            OpenAIAPIKeyMissingError: If the API key is not found in the
                environment variables.
            ValueError: If the API key is not set in the class attribute.
        """
        if getattr(self, "api_key_env_variable", None) is None:
            msg = (
                "You need to set the `api_key_env_variable` class attribute "
                "in the subclass.\n"
            )
            raise ValueError(msg)
        if self.api_key_env_variable not in os.environ:
            msg = (
                f"You need to set the {self.api_key_env_variable} "
                "environment variable.\n"
            )
            raise OpenAIAPIKeyMissingError(msg)

        return os.environ[self.api_key_env_variable]
