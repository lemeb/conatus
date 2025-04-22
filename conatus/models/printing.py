"""Mixin for printing messages during the AI model call."""

from __future__ import annotations

import os
import shutil
import sys
import time
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING, Any, Literal

from conatus.utils.printshop import grey

if TYPE_CHECKING:
    from conatus.models.config import ModelConfig
    from conatus.models.inputs_outputs.content_parts import (
        AssistantAIMessageContentToolCallPart,
        IncompleteAssistantAIMessageContentToolCallPart,
    )
    from conatus.models.inputs_outputs.response import (
        AIResponse,
        IncompleteAIResponse,
    )

DEFAULT_STDOUT_MODE: Literal["preview"] = "preview"


class AIModelPrintingMixin:
    """Mixin for printing messages during the AI model call."""

    stdout_mode: Literal["silent", "preview", "normal", "non_tty"] = (
        DEFAULT_STDOUT_MODE
    )
    """The mode for printing the messages.

    - `'normal'`: Notify the user that we're waiting for a response, and then
        that we're receiving the response, displaying the number of chunks
        received so far.

    - `'preview'`: Preview the response with a fancy output that updates as the
        response chunks are received. Only works if the response is a stream. If
       `preview` is set and the response is not a stream, it will default
        to `'normal'`.

    - `'silent'`: Do not print anything to the standard output.

    Note that if we detect that we are running in a non TTY environment, we
    will use a special mode called `'non_tty'`, unless the user asked for
    `'silent'`.
    """

    model_name: str
    """The name of the model."""

    terminal_width: int
    """The width of the terminal."""

    terminal_height: int
    """The height of the terminal."""

    lines_to_clear: int
    """The number of lines to clear after printing the message.

    This number might increase over time if the message gets long.
    """

    i: int
    """The index of the response."""

    last_print_ts: datetime
    """The timestamp of the last print."""

    delta_between_prints: timedelta
    """The time delta between prints."""

    def __init__(
        self,
        config: ModelConfig,
    ) -> None:
        """Initialize the printing mixin.

        Args:
            config: The configuration for the model.
        """
        self.stdout_mode = config.stdout_mode or self.stdout_mode
        # If the output is not a terminal, we don't use ANSI codes
        if not sys.stdout.isatty() and config.stdout_mode != "silent":
            self.stdout_mode = (
                "non_tty"
                if os.environ.get("ALWAYS_USE_MOCK", "false") == "true"
                else (config.stdout_mode or "normal")
            )
        if isinstance(config.model_name, str):
            self.model_name = config.model_name
        else:
            self.model_name = "model"
        self.terminal_width = shutil.get_terminal_size().columns
        self.terminal_height = shutil.get_terminal_size().lines
        self.lines_to_clear = 1
        self.i = 0
        self._no_chunks_received: bool = True
        self.last_print_ts = datetime.now(timezone.utc)
        self.delta_between_prints = timedelta(milliseconds=50)

    ############################################################################
    # CONVENIENCE METHODS
    ############################################################################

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
        sys.stdout.write(text)  # pyright: ignore[reportUnusedCallResult]
        if flush:
            sys.stdout.flush()  # pyright: ignore[reportUnusedCallResult]

    @staticmethod
    def _stdout_flush() -> None:
        """Flush the standard output."""
        sys.stdout.flush()  # pyright: ignore[reportUnusedCallResult]

    ############################################################################
    # PRINTING METHODS
    # They should be used in the following order:
    #
    # 1. print_before_sending
    # 2. write_preview_response
    # 3. clean_after_receiving
    ############################################################################

    def print_before_sending(
        self,
        message: str | None = None,
    ) -> None:
        """Print a user-facing message before the AI model call.

        Args:
            message: The message to print. If not provided, the default
                message will be used.
        """
        message = (
            f"Waiting for response from {self.model_name}..."
            if message is None
            else message
        )
        optional_newline = "\n" if self.stdout_mode == "preview" else ""
        if self.stdout_mode != "silent":
            self._stdout_write(
                grey(message) + optional_newline,
                flush=True,
            )
        self.i = 0
        self._no_chunks_received = False

    def write_preview_response(
        self,
        response: IncompleteAIResponse[Any] | AIResponse[Any],  # pyright: ignore[reportExplicitAny]
    ) -> None:
        """Write the preview response.

        This method handles real-time updating of the AI model's response,
        showing:

            - The current message content
            - Any tool/function calls
            - Token usage statistics

        The display is updated in-place using ANSI escape sequences for smooth
        updates. We also calculate the number of lines to clear after writing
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

        # If the last print was too recent, we don't print again
        now: datetime = datetime.now(timezone.utc)

        if self.i > 2 and (  # noqa: PLR2004
            self.last_print_ts + self.delta_between_prints > now
        ):
            return None

        self.last_print_ts = now

        # If we're not in preview mode, we will write something simpler
        if self.stdout_mode != "preview":
            return self._write_non_preview_response()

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

        msg_content_lines_len = len(message_content_lines)
        lines_msg_content_to_print = min(
            msg_content_lines_len, self.terminal_height - 3
        )

        new_lines_to_clear = 3 + lines_msg_content_to_print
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
        start_idx = msg_content_lines_len - lines_msg_content_to_print
        for j in range(start_idx, msg_content_lines_len):
            self._stdout_write(" " * self.terminal_width + "\r")
            self._stdout_write(grey(f"         {message_content_lines[j]}\n"))

        self._stdout_write(" " * self.terminal_width + "\r")  # clear line 2
        self._stdout_write(grey(f"Tool calls: {pp_tool_calls}\n"))

        self._stdout_write(" " * self.terminal_width + "\r")  # clear line 3
        self._stdout_write(grey(f"Total tokens: {total_tokens}"), flush=True)

        self.lines_to_clear = new_lines_to_clear
        return None

    def _write_non_preview_response(self) -> None:
        """Write the non preview response.

        Args:
            response: The response to write.
        """
        # NOTE: In general, all tests will never run in a non-TTY environment,
        # so we ignore this coverage.
        if (
            self.stdout_mode == "non_tty" and self._no_chunks_received
        ):  # pragma: no cover
            self._stdout_write(
                grey("\rThe AI is responding, hang tight... "),
                flush=True,
            )
            self._no_chunks_received = False
        if self.stdout_mode == "normal":
            self._stdout_write(
                grey(
                    "\rThe AI is responding, hang tight... "
                    f"(We have received {self.i} chunks so far)"
                ),
                flush=True,
            )
            self.lines_to_clear = 2

    def clean_after_receiving(self) -> None:
        """Clean the terminal after the AI model call."""
        self._no_chunks_received = True
        self.i = 0
        if self.stdout_mode not in {"silent", "non_tty"}:
            self._clean_preview_response()

    ############################################################################
    # INTERNAL METHODS
    ############################################################################

    def _clean_preview_response(self, *, debug_mode: bool = False) -> None:
        """Clean the preview response.

        Pro tip: To debug, use `time.sleep(1)` to see how the preview response
        is updated.

        Args:
            debug_mode: Whether to run in debug mode.
        """
        # Move cursor up by `self.lines_to_clear - 1` lines
        # We do this in a loop instead of a single call to `sys.stdout.write`
        # because there '\033[0A' is equivalent to '\033[1A', even though
        # there's a difference to us.
        time.sleep(3) if debug_mode else None
        for _ in range(self.lines_to_clear):
            time.sleep(0.5) if debug_mode else None
            self._stdout_write("\r\033[0A")
        # This is important because otherwise you run of the risk of
        # only cleaning a horizontal part of the terminal.
        # Clear the lines
        time.sleep(3) if debug_mode else None
        for _ in range(self.lines_to_clear + 1):
            time.sleep(0.5) if debug_mode else None
            self._stdout_write(" " * self.terminal_width + "\n" + "\r")

        time.sleep(3) if debug_mode else None
        # Move cursor up again
        for _ in range(self.lines_to_clear + 1):
            time.sleep(0.5) if debug_mode else None
            self._stdout_write("\r\033[0A")
        time.sleep(3) if debug_mode else None

        self._stdout_flush()

    @staticmethod
    def _pretty_print_tool_calls(
        tool_call_content_parts: list[
            IncompleteAssistantAIMessageContentToolCallPart
        ]
        | list[AssistantAIMessageContentToolCallPart]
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
            tool_call = tool_call_content_part.tool_call  # type: ignore[attr-defined]
            tool_calls_str += (
                f"{tool_call.name}({tool_call.returned_arguments}"
            ) + ("..." if i == len(tool_call_content_parts) - 1 else ")")
        return tool_calls_str
