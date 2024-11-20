"""Humble logger."""

import logging
from typing import ClassVar, override

logging_map = {
    "DEBUG": logging.DEBUG,
    "INFO": logging.INFO,
    "WARNING": logging.WARNING,
    "ERROR": logging.ERROR,
    "CRITICAL": logging.CRITICAL,
}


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
    fmt: str = (
        "%(asctime)s - %(name)s - %(levelname)s - "
        "%(message)s (%(filename)s:%(lineno)d)"
    )

    FORMATS: ClassVar[dict[int, str]] = {
        logging.DEBUG: grey + fmt + reset,
        logging.INFO: white + fmt + reset,
        logging.WARNING: yellow + fmt + reset,
        logging.ERROR: red + fmt + reset,
        logging.CRITICAL: bold_red + fmt + reset,
    }

    @override
    def format(self, record: logging.LogRecord) -> str:
        """Format the log record (a.k.a message).

        Returns:
            The formatted record.
        """
        log_fmt = self.FORMATS.get(record.levelno)
        formatter = logging.Formatter(log_fmt)
        return formatter.format(record)


def setup_logger(level: str = "DEBUG") -> logging.Logger:
    """Set up the logger.

    Returns:
        The logger.
    """
    logger = logging.getLogger("conatus")
    logger.setLevel(logging_map[level])

    # create console handler with a higher log level
    ch = logging.StreamHandler()
    ch.setLevel(logging_map[level])
    ch.setFormatter(CustomFormatter())
    logger.addHandler(ch)
    return logger
