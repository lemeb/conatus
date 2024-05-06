"""Various custom errors."""


class ActionParamValidationError(Exception):
    """ActionParam validation error class."""

    def __init__(self, message: str) -> None:
        """Initialize the ActionParamValidationError class.

        Args:
            message: The error message.
        """
        super().__init__(message)
