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


def yellow(text: str, *, colors: bool = True) -> str:
    """Return yellow text.

    Args:
        text: The text to color.
        colors: Whether to use colors in the output. Defaults to True.

    Returns:
        The colored text.
    """
    return f"\033[93m{text}\033[0m" if colors else text


def print_h2(text: str) -> None:
    """Print a text with a header 2 format.

    Args:
        text: The text to print.
    """
    print(f"{yellow('==')} {blue(text)}")


def print_h3(text: str) -> None:
    """Print a text with a header 3 format.

    Args:
        text: The text to print.
    """
    print(f"{yellow('===')} {blue(text)}")


def print_h4(text: str) -> None:
    """Print a text with a header 4 format.

    Args:
        text: The text to print.
    """
    print(f"{yellow('====')} {blue(text)}")


def end_str(text: str, limit: int) -> str:
    """Return a string to indicate a truncated value.

    Args:
        text: The text to check.
        limit: The limit of characters to print.

    Returns:
        The truncated string.
    """
    return "... (truncated)" if len(text) > limit else ""


def print_body(text: str, limit: int = 200) -> None:
    """Print a text with a body format.

    Args:
        text: The text to print.
        limit: The limit of characters to print. Defaults to 200.
    """
    print(f"{text[:limit]}{end_str(text, limit)}")


def print_kv(key: str, value: str, limit: int = 200) -> None:
    """Print a key-value pair.

    Args:
        key: The key to print.
        value: The value to print.
        limit: The limit of characters to print. Defaults to 200.
    """
    print(f"{green(key)}: {value[:limit]}{end_str(value, limit)}")


def print_grey(text: str, limit: int = 200) -> None:
    """Print a text with a grey format.

    Args:
        text: The text to print.
        limit: The limit of characters to print. Defaults to 200.
    """
    print_body(grey(text), limit=limit)
