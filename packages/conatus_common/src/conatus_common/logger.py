"""Humble logger."""

import logging
import os
import sys
from typing import ClassVar

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

logging_map = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}

# Default logging level if not set in environment
DEFAULT_LOG_LEVEL = "INFO"

# Environment variable name for logging level
LOG_LEVEL_ENV_VAR = "CTUS_LOG_LEVEL"

LOGGER_NAME = "conatus"


class CustomFormatter(logging.Formatter):
    """Our custom formatter.

    Adds a few colors and opinionated settings. That's sort of it!
    """

    grey: str = "\033[97;40m"
    white: str = "\033[99m"
    yellow: str = "\033[93m"
    red: str = "\033[91m"
    bold_red: str = "\033[31m"
    reset: str = "\033[0m"
    fmt: str = "%(levelname)s: %(message)s"

    def __init__(self) -> None:
        """Initialize the formatter."""
        super().__init__()
        self.FORMATS: dict[int, str] = {
            logging.DEBUG: self.grey + self.get_format() + self.reset,
            logging.INFO: self.white + self.get_format() + self.reset,
            logging.WARNING: self.yellow + self.get_format() + self.reset,
            logging.ERROR: self.red + self.get_format() + self.reset,
            logging.CRITICAL: self.bold_red + self.get_format() + self.reset,
        }

    def get_format(self) -> str:
        """Return the format string to use.

        This method can be overridden by subclasses to customize the format.

        Returns:
            The format string.
        """
        return self.fmt

    @override
    def format(self, record: logging.LogRecord) -> str:
        """Format the log record (a.k.a message).

        Returns:
            The formatted record.
        """
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt)
        return formatter.format(record)


class DevFormatter(CustomFormatter):
    """Custom formatter with more detailed information for development."""

    fmt: str = (
        "%(asctime)s - %(name)s - %(levelname)s - "
        "%(message)s (%(filename)s:%(lineno)d)"
    )


class ConatusLogger:
    """Singleton logger class that can be imported and used across modules."""

    instance: logging.Logger | None = None
    is_dev: ClassVar[bool | None] = None
    current_ll: ClassVar[str | None] = None

    @classmethod
    def set_handlers(
        cls, logger: logging.Logger, log_level: str, *, dev: bool = False
    ) -> logging.Logger:
        """Set up the logger handlers.

        Will wipe out any existing handlers.

        Args:
            logger: The logger instance.
            log_level: The logging level.
            dev: Whether to use development settings. Defaults to False.

        Returns:
            The configured logger instance.
        """
        for handler in logger.handlers:
            logger.removeHandler(handler)

        ch = logging.StreamHandler()
        ch.setLevel(logging_map[log_level])
        formatter = CustomFormatter() if not dev else DevFormatter()
        ch.setFormatter(formatter)
        logger.addHandler(ch)
        return logger

    @classmethod
    def get_logger(
        cls, *, log_level: str | None = None, dev: bool | None = None
    ) -> logging.Logger:
        """Get or create the logger instance.

        If the argument `dev` or `log_level` does not correspond to the
        current settings, the logger is reconfigured.

        Note that the logger is modified in place; you can't create two
        different logger instances with different settings.

        The hierarchy of settings for these arguments is as follows:
        1. The argument passed to this function
        2. The current settings
        3. The environment variable (for log_level, `CTUS_LOG_LEVEL`)
        4. The default values (for log_level, `INFO` and for dev, `False`)

        Args:
            log_level: The logging level. Defaults to None.
            dev: Whether to use development settings. Defaults to None.

        Returns:
            The configured logger instance. Note that the logger is modified
                in place.
        """
        # The argument passed in takes precedence,
        # then the current settings,
        # then the environment variable, then the default
        if log_level is None and cls.current_ll is not None:
            log_level = cls.current_ll
        elif log_level is None:
            ll_env = os.getenv(LOG_LEVEL_ENV_VAR, DEFAULT_LOG_LEVEL).upper()
            log_level = ll_env if ll_env in logging_map else DEFAULT_LOG_LEVEL

        if dev is None and cls.is_dev is not None:
            dev = cls.is_dev
        elif dev is None:
            dev = False

        logger = logging.getLogger(LOGGER_NAME)
        logger.setLevel(logging_map[log_level])
        logger = cls.set_handlers(logger, log_level, dev=dev)
        cls.instance = logger

        cls.is_dev = dev
        cls.current_ll = log_level
        return cls.instance


# Create a default logger instance that can be imported directly
logger = ConatusLogger.get_logger()
