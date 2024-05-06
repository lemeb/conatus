import logging

from conatus.utils.logger import setup_logger


def test_logger() -> None:
    logger = setup_logger("DEBUG")
    assert logger.level == logging.DEBUG


def test_logger_info_print() -> None:
    logger = setup_logger("INFO")
    logger.info("This is an info message")
