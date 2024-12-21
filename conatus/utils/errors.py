"""Various custom errors."""


class ActionParamValidationError(Exception):
    """ActionParam validation error class."""

    def __init__(self, message: str) -> None:
        """Initialize the ActionParamValidationError class.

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
