"""Our humble print shop."""


def blue(text: str) -> str:
    """Return blue text."""
    return f"\033[94m{text}\033[0m"


def green(text: str) -> str:
    """Return green text."""
    return f"\033[92m{text}\033[0m"


def grey(text: str) -> str:
    """Return grey text."""
    return f"\033[90m{text}\033[0m"


def red(text: str) -> str:
    """Return red text."""
    return f"\033[91m{text}\033[0m"
