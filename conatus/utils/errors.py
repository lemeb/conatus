"""Various custom errors."""


class PassiveActionCannotReturnError(Exception):
    """Passive action cannot return error class."""

    def __init__(self, message: str, implied_sig_str: str) -> None:
        """Initialize the PassiveActionCannotReturnError class.

        Args:
            message: The error message.
            implied_sig_str: The string representation of the type hint that
                caused the error.
        """
        message = (
            f"{message} -- The return value {implied_sig_str} is incorrect."
        )
        super().__init__(message)


class ActionParamValidationError(Exception):
    """ActionParam validation error class."""

    def __init__(self, message: str) -> None:
        """Initialize the ActionParamValidationError class.

        Args:
            message: The error message.
        """
        super().__init__(message)


class WrongArgsToAgentRunError(Exception):
    """Wrong arguments to `Agent.run` error class."""

    def __init__(self, message: str) -> None:
        """Initialize the WrongArgsToAgentRunError class.

        Args:
            message: The error message.
        """
        super().__init__(message)


class NoAvailableActionsError(Exception):
    """No available actions error class."""

    def __init__(self, message: str) -> None:
        """Initialize the NoAvailableActionsError class.

        Args:
            message: The error message.
        """
        super().__init__(message)


class EmptyActionListError(Exception):
    """Empty action list error class."""

    def __init__(self, message: str) -> None:
        """Initialize the EmptyActionListError class.

        Args:
            message: The error message.
        """
        super().__init__(message)


class NoCompatibleVariablesFoundForNonJSONSerializableError(Exception):
    """No compatible variables found for non-JSON serializable parameter."""

    def __init__(self, message: str) -> None:
        """Initialize the class.

        Args:
            message: The error message.
        """
        super().__init__(message)


class InvalidStepNumberError(Exception):
    """Invalid step number error class."""

    def __init__(self, message: str) -> None:
        """Initialize the class.

        Args:
            message: The error message.
        """
        super().__init__(message)


class AvailableActionNotFoundError(Exception):
    """Available action not found error class."""

    def __init__(self, message: str) -> None:
        """Initialize the class.

        Args:
            message: The error message.
        """
        super().__init__(message)


class MissingDependencyError(Exception):
    """Missing dependency error class."""

    def __init__(self, message: str) -> None:
        """Initialize the class.

        Args:
            message: The error message.
        """
        super().__init__(message)


class AIModelAPIKeyMissingError(Exception):
    """AI model API key missing error class."""

    def __init__(self, message: str) -> None:
        """Initialize the class.

        Args:
            message: The error message.
        """
        super().__init__(message)


class NotRetrievableActionLacksReasonError(Exception):
    """An Action is not recipe retrievable but lacks a reason why."""

    def __init__(self, message: str) -> None:
        """Initialize the class.

        Args:
            message: The error message.
        """
        super().__init__(message)


class NoRunResultFoundError(Exception):
    """No run result found error class."""

    def __init__(self, message: str) -> None:
        """Initialize the class.

        Args:
            message: The error message.
        """
        super().__init__(message)
