"""Our humble print shop."""


def blue(text: str, *, colors: bool = True) -> str:
    """Return blue text.

    Args:
        text: The text to color.
        colors: Whether to use colors in the output. Defaults to True.

    Returns:
        The colored text.
    """
    return f"\033[94m{text}\033[0m" if colors else text


def green(text: str, *, colors: bool = True) -> str:
    """Return green text.

    Args:
        text: The text to color.
        colors: Whether to use colors in the output. Defaults to True.

    Returns:
        The colored text.
    """
    return f"\033[92m{text}\033[0m" if colors else text


def grey(text: str, *, colors: bool = True) -> str:
    """Return grey text.

    Args:
        text: The text to color.
        colors: Whether to use colors in the output. Defaults to True.

    Returns:
        The colored text.
    """
    return f"\033[90m{text}\033[0m" if colors else text
