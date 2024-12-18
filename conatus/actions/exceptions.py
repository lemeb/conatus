"""Exceptions related to `Action`s."""


class ActionFunctionNotFoundError(Exception):
    """Error raised when no action function was found in a class."""

    def __init__(self, class_name: str) -> None:
        """Initialize the exception.

        Args:
            class_name: Name of the class where no action function was found.
        """
        super().__init__(f"No action function found in class {class_name}")


class MultipleActionFunctionsError(Exception):
    """Error raised when multiple action functions were found in a class."""

    def __init__(self, class_name: str) -> None:
        """Initialize the exception.

        Args:
            class_name: Name of the class where multiple action functions
                were found.
        """
        super().__init__(
            f"Multiple action functions found in class {class_name}"
        )


class DocstringParsingError(Exception):
    """Error raised when parsing a docstring fails."""


class FunctionExtractionError(Exception):
    """Error raised when extracting function information fails.

    This error is meant to be raised when logical errors are found (e.g.
    there is a mismatch between what's written in the docstring and what's
    written in the signature.)
    """


class ActionWrongParamsError(Exception):
    """Error raised when the action is called with wrong parameters."""


class ActionParamValidationError(Exception):
    """Error raised when the action is called with wrong parameters.

    This errors should be raised when Pydantic rejects the input arguments.
    For now, the program will crash. Eventually, we'll want to catch it and
    enable the LLM to try to fix the input arguments.
    """


class OpenAIStrictCastError(Exception):
    """Error raised when the OpenAI schema is not valid for strict mode."""
