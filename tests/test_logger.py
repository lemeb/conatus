import logging

import pytest

# Import the module under test
from conatus.utils.logger import (
    DEFAULT_LOG_LEVEL,
    LOG_LEVEL_ENV_VAR,
    LOGGER_NAME,
    ConatusLogger,
    DevFormatter,
    logging_map,
)


@pytest.fixture
def reset_logger():  # type: ignore[no-untyped-def] # noqa: ANN201
    """Reset logger state between tests."""
    logger = logging.getLogger(LOGGER_NAME)
    old_handlers = logger.handlers[:]
    logger.handlers.clear()

    # Reset class variables
    ConatusLogger.instance = None
    ConatusLogger.is_dev = None
    ConatusLogger.current_ll = None

    yield

    # Restore original state
    logger.handlers.clear()
    for h in old_handlers:
        logger.addHandler(h)


def test_default_logger_level(reset_logger):  # type: ignore[no-untyped-def] # noqa: ANN201, ANN001, ARG001 # pyright: ignore[reportUnknownParameterType, reportMissingParameterType, reportUnusedParameter]
    """Test that logger initializes with default level."""
    logger = ConatusLogger.get_logger()
    assert logger.level == logging_map[DEFAULT_LOG_LEVEL]


def test_logger_singleton(reset_logger):  # type: ignore[no-untyped-def] # noqa: ANN201, ANN001, ARG001 # pyright: ignore[reportUnknownParameterType, reportMissingParameterType, reportUnusedParameter]
    """Test that logger maintains singleton pattern."""
    logger1 = ConatusLogger.get_logger()
    logger2 = ConatusLogger.get_logger()
    assert logger1 is logger2


def test_env_var_log_level(reset_logger, monkeypatch):  # type: ignore[no-untyped-def] # noqa: ANN201, ANN001, ARG001 # pyright: ignore[reportUnknownParameterType, reportMissingParameterType, reportUnusedParameter]
    """Test that environment variable sets log level."""
    monkeypatch.setenv(LOG_LEVEL_ENV_VAR, "DEBUG")  # pyright: ignore[reportUnknownMemberType]
    logger = ConatusLogger.get_logger()
    assert logger.level == logging_map["DEBUG"]


def test_invalid_env_var_falls_back_to_default(reset_logger, monkeypatch):  # type: ignore[no-untyped-def] # noqa: ANN201, ANN001, ARG001 # pyright: ignore[reportUnknownParameterType, reportMissingParameterType, reportUnusedParameter]
    """Test that invalid environment variable falls back to default."""
    monkeypatch.setenv(LOG_LEVEL_ENV_VAR, "INVALID_LEVEL")  # pyright: ignore[reportUnknownMemberType]
    logger = ConatusLogger.get_logger()
    assert logger.level == logging_map[DEFAULT_LOG_LEVEL]


def test_explicit_log_level_overrides_env(reset_logger, monkeypatch):  # type: ignore[no-untyped-def] # noqa: ANN201, ANN001, ARG001 # pyright: ignore[reportUnknownParameterType, reportMissingParameterType, reportUnusedParameter]
    """Test that explicitly passed log level overrides environment variable."""
    monkeypatch.setenv(LOG_LEVEL_ENV_VAR, "DEBUG")  # pyright: ignore[reportUnknownMemberType]
    logger = ConatusLogger.get_logger(log_level="ERROR")
    assert logger.level == logging_map["ERROR"]


def test_log_level_persistence(reset_logger):  # type: ignore[no-untyped-def] # noqa: ANN201, ANN001, ARG001 # pyright: ignore[reportUnknownParameterType, reportMissingParameterType, reportUnusedParameter]
    """Test that log level persists between calls."""
    _ = ConatusLogger.get_logger(log_level="DEBUG")
    logger2 = ConatusLogger.get_logger()
    assert logger2.level == logging_map["DEBUG"]


def test_handler_replacement(reset_logger):  # type: ignore[no-untyped-def] # noqa: ANN201, ANN001, ARG001 # pyright: ignore[reportUnknownParameterType, reportMissingParameterType, reportUnusedParameter]
    """Test that handlers are properly replaced when settings change."""
    logger = ConatusLogger.get_logger(dev=False)
    initial_handlers = len(logger.handlers)

    # Change to dev mode
    logger = ConatusLogger.get_logger(dev=True)
    assert len(logger.handlers) == initial_handlers

    # Verify handler is DevFormatter
    assert isinstance(logger.handlers[0].formatter, DevFormatter)
