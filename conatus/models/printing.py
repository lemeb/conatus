"""Mixin for printing messages during the AI model call."""

from __future__ import annotations

import shutil
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal

from conatus.utils.printshop import grey

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )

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


class DisplayParams(TypedDict):
    """Type definition for display parameters."""

    start_idx: int
    msg_content_lines_len: int
    new_lines_to_clear: int
    pp_tool_calls: str
    total_tokens: int


_MIN_CHUNKS_BEFORE_PRINTING_PREVIEW = 2
_MIN_LEN_BEFORE_PRINTING_PREVIEW = 5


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

    debug_mode: bool = False
    """Whether to run in debug mode."""

    def __init__(
        self,
        config: ModelConfig,
        *,
        debug_mode: bool | None = None,
    ) -> None:
        """Initialize the printing mixin.

        Args:
            config: The configuration for the model.
            debug_mode: Whether to run in debug mode.
        """
        self.stdout_mode = config.stdout_mode or self.stdout_mode
        # If the output is not a terminal, we don't use ANSI codes
        if not sys.stdout.isatty() and config.stdout_mode != "silent":
            self.stdout_mode = (
                "non_tty"
                if not config.use_mock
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
        self.debug_mode = (
            debug_mode
            if debug_mode is not None
            else getattr(self, "debug_mode", False)
        )
        if not self.debug_mode:  # pragma: no branch
            return

        # Initialize the debug buffer to write to debug.txt
        with Path("debug.txt").open(
            "w", encoding="utf-8"
        ) as f:  # pragma: no cover
            _ = f.write(
                "=== Debug Log Started ===\n"
                f"Is stdout a tty? {sys.stdout.isatty()}\n"
                f"Terminal size: {self.terminal_width}x{self.terminal_height}\n"
            )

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

        response_text = response.message_received.all_text or " "
        # If not enough time has passed since last print, skip this update
        if not self._should_update_preview(response_text):
            return None

        # If we're not in preview mode, we will write something simpler
        if self.stdout_mode != "preview":
            return self._write_non_preview_response()

        # Prepare the message content for display
        max_len = self.terminal_width - 15
        message_content_lines = self._prepare_message_content_lines(
            response, max_len
        )

        # Calculate display parameters
        display_params = self._calculate_display_parameters(
            message_content_lines, response, max_len
        )

        # Update the display - explicitly cast to int to avoid type errors
        new_lines_to_clear: int = display_params["new_lines_to_clear"]
        self._update_terminal_cursor(new_lines_to_clear)
        self._write_message_content(message_content_lines, display_params)

        # Update lines to clear for next time
        self.lines_to_clear = new_lines_to_clear - 1

        return None

    def _should_update_preview(self, response_text: str) -> bool:
        """Determine whether we should update the preview.

        We update the preview if we have received more than 2 chunks, and if
        enough time has passed since the last update.

        Returns:
            response_text: The text to check.
            bool: Whether we should update the preview.
        """
        now: datetime = datetime.now(timezone.utc)
        over_min_chunks = self.i > _MIN_CHUNKS_BEFORE_PRINTING_PREVIEW
        enough_time_passed = (
            self.last_print_ts + self.delta_between_prints
        ) < now
        min_len_reached = len(response_text) > _MIN_LEN_BEFORE_PRINTING_PREVIEW
        if over_min_chunks or enough_time_passed or min_len_reached:
            self.last_print_ts = now
            return True
        return False

    def _prepare_message_content_lines(
        self,
        response: IncompleteAIResponse[Any] | AIResponse[Any],  # pyright: ignore[reportExplicitAny]
        max_len: int,
    ) -> list[str]:
        """Split message content into displayable lines.

        Args:
            response: The response to split.
            max_len: The maximum length of a line.

        Returns:
            list[str]: The list of lines.
        """
        _ = self
        response_text = response.message_received.all_text or " "
        message_content = response_text.replace("\n", "\\n")

        # Split message_content every `max_len` characters, or until a newline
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

        return message_content_lines

    def _calculate_display_parameters(
        self,
        message_content_lines: list[str],
        response: IncompleteAIResponse[Any] | AIResponse[Any],  # pyright: ignore[reportExplicitAny]
        max_len: int,
    ) -> DisplayParams:
        """Calculate parameters needed for display.

        Args:
            message_content_lines: The lines of the message content.
            response: The response to calculate the display parameters for.
            max_len: The maximum length of a line.

        Returns:
            DisplayParams: The display parameters.
        """
        msg_content_lines_len = len(message_content_lines)
        lines_msg_content_to_print = min(
            msg_content_lines_len, self.terminal_height - 4
        )
        start_idx = max(
            1, (msg_content_lines_len - lines_msg_content_to_print) + 1
        )

        new_lines_to_clear = 3 + lines_msg_content_to_print
        pp_tool_calls = self._pretty_print_tool_calls(
            response.message_received.tool_call_content_parts
        ).replace("\n", " ")[:max_len]
        total_tokens = getattr(response.usage, "total_tokens", 0)

        if self.debug_mode:  # pragma: no cover
            self.write_debug(
                f"Message content lines len: {msg_content_lines_len}\n"
                f"Lines msg content to print: {lines_msg_content_to_print}\n"
                f"Lines to clear: {self.lines_to_clear}\n"
                f"New lines to clear: {new_lines_to_clear}\n"
                f"Range: {start_idx} to {msg_content_lines_len - 1}\n"
            )

        return {
            "start_idx": start_idx,
            "msg_content_lines_len": msg_content_lines_len,
            "new_lines_to_clear": new_lines_to_clear,
            "pp_tool_calls": pp_tool_calls,
            "total_tokens": total_tokens,
        }

    def _update_terminal_cursor(self, new_lines_to_clear: int) -> None:
        """Position the cursor for writing new content."""
        if self.i > 1:
            self._stdout_write(f"\033[{self.lines_to_clear}A\r")
            for _ in range(new_lines_to_clear):
                self._stdout_write(" " * self.terminal_width + "\n")
            self._stdout_write(f"\033[{new_lines_to_clear}A")
        else:
            self._stdout_write("\r")  # move cursor up 1 line

    def _write_message_content(
        self, message_content_lines: list[str], display_params: DisplayParams
    ) -> None:
        """Write the message content to stdout."""
        lines_printed = 0

        # Write the first line of content
        text = (
            " " * self.terminal_width
            + "\r"
            + grey(f"Message: {message_content_lines[0]}\n")
        )
        self._stdout_write(text)
        lines_printed += 1

        # Write subsequent lines of content
        start_idx = display_params["start_idx"]
        msg_content_lines_len = display_params["msg_content_lines_len"]
        for j in range(start_idx, msg_content_lines_len):
            text = (
                " " * self.terminal_width
                + "\r"
                + grey(f"         {message_content_lines[j]}\n")
            )
            self._stdout_write(text)
            lines_printed += 1

        # Write tool calls
        pp_tool_calls = display_params["pp_tool_calls"]
        self._stdout_write(
            " " * self.terminal_width
            + "\r"
            + grey(f"Tool calls: {pp_tool_calls}\n")
        )
        lines_printed += 1

        # Write token usage
        total_tokens = display_params["total_tokens"]
        text = (
            " " * self.terminal_width
            + "\r"
            + grey(f"Total tokens: {total_tokens}\n")
        )
        self._stdout_write(text)
        lines_printed += 1

        if self.debug_mode:  # pragma: no cover
            new_lines_to_clear = display_params["new_lines_to_clear"]
            self.write_debug(
                f"Lines printed: {lines_printed}\n"
                f"Lines to clear: {new_lines_to_clear}\n"
            )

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
            self._clean_preview_response(debug_mode=self.debug_mode)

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

    def write_debug(self, message: str) -> None:
        """Write debug information to the debug buffer.

        Args:
            message: The debug message to write.
        """
        with Path("debug.txt").open(
            "a", encoding="utf-8"
        ) as f:  # pragma: no cover
            _ = f.write(f"[{self.i}] {message}\n")
            f.flush()
