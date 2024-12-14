"""Errors related to Actions."""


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
