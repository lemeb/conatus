import logging
from collections.abc import Generator

import pytest

# Import the module under test
from conatus.actions.utils.type_hint_handling import ParamType
from conatus.utils.logger import (
    DEFAULT_LOG_LEVEL,
    LOG_LEVEL_ENV_VAR,
    LOGGER_NAME,
    ConatusLogger,
    DevFormatter,
    logging_map,
)


@pytest.fixture
def reset_logger() -> Generator[ParamType]:
    """Reset logger state between tests."""
    logger = logging.getLogger(LOGGER_NAME)
    old_handlers = logger.handlers[:]
    logger.handlers.clear()

    # Reset class variables
    ConatusLogger.instance = None
    ConatusLogger.is_dev = None
    ConatusLogger.current_ll = None

    yield None

    # Restore original state
    logger.handlers.clear()
    for h in old_handlers:
        logger.addHandler(h)


def test_default_logger_level(reset_logger: ParamType) -> None:
    """Test that logger initializes with default level."""
    _ = reset_logger
    logger = ConatusLogger.get_logger()
    assert logger.level == logging_map[DEFAULT_LOG_LEVEL]


def test_logger_singleton(reset_logger: ParamType) -> None:
    """Test that logger maintains singleton pattern."""
    _ = reset_logger
    logger1 = ConatusLogger.get_logger()
    logger2 = ConatusLogger.get_logger()
    assert logger1 is logger2


def test_env_var_log_level(
    reset_logger: ParamType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that environment variable sets log level."""
    _ = reset_logger
    monkeypatch.setenv(LOG_LEVEL_ENV_VAR, "DEBUG")
    logger = ConatusLogger.get_logger()
    assert logger.level == logging_map["DEBUG"]


def test_invalid_env_var_falls_back_to_default(
    reset_logger: ParamType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that invalid environment variable falls back to default."""
    _ = reset_logger
    monkeypatch.setenv(LOG_LEVEL_ENV_VAR, "INVALID_LEVEL")
    logger = ConatusLogger.get_logger()
    assert logger.level == logging_map[DEFAULT_LOG_LEVEL]


def test_explicit_log_level_overrides_env(
    reset_logger: ParamType, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test that explicitly passed log level overrides environment variable."""
    _ = reset_logger
    monkeypatch.setenv(LOG_LEVEL_ENV_VAR, "DEBUG")
    logger = ConatusLogger.get_logger(log_level="ERROR")
    assert logger.level == logging_map["ERROR"]


def test_log_level_persistence(reset_logger: ParamType) -> None:
    """Test that log level persists between calls."""
    _ = reset_logger
    __ = ConatusLogger.get_logger(log_level="DEBUG")
    logger2 = ConatusLogger.get_logger()
    assert logger2.level == logging_map["DEBUG"]


def test_handler_replacement(reset_logger: ParamType) -> None:
    """Test that handlers are properly replaced when settings change."""
    _ = reset_logger
    logger = ConatusLogger.get_logger(dev=False)
    initial_handlers = len(logger.handlers)

    # Change to dev mode
    logger = ConatusLogger.get_logger(dev=True)
    assert len(logger.handlers) == initial_handlers

    # Verify handler is DevFormatter
    assert isinstance(logger.handlers[0].formatter, DevFormatter)
