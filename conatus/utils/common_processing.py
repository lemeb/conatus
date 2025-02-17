"""Common processing functions across all modules."""

import re
from typing import Literal, overload

from conatus.utils.reserved_names import (
    CONATUS_RESERVED_NAMES,
    PYTHON_BUILTIN_NAMES,
)


def check_name_is_not_reserved(
    name: str, kind: Literal["action", "variable"]
) -> None:
    """Check if the name of an action or variable is not reserved.

    # For [`Action`][conatus.actions.Action] classes and subclasses

    In general, this function will be called when the `name` attribute is
    set on the class. But if you want to do modifications before the
    class is created, you can call this function directly.

    # For inputs and outputs of [`Agent`][conatus.agents.Agent]

    This function will be called when the inputs and outputs are
    normalized.

    Args:
        name: The name to check.
        kind: The kind of the name. Either "action" or "variable".

    Raises:
        ValueError: If the name is reserved.
    """
    if name in PYTHON_BUILTIN_NAMES:
        msg = (
            f"The name of this {kind} ('{name}') overrides a Python "
            "built-in name. Please choose a different name."
        )
        raise ValueError(msg)

    if name in CONATUS_RESERVED_NAMES:
        msg = (
            f"The name of this {kind} ('{name}') overrides a Conatus "
            "reserved name. Please choose a different name."
        )
        raise ValueError(msg)


@overload
def generate_import_statement(
    t: type, *, skip_if_builtin: Literal[False]
) -> tuple[str, str]: ...


@overload
def generate_import_statement(
    t: type, *, skip_if_builtin: Literal[True] = True
) -> tuple[str, str] | None: ...


def generate_import_statement(
    t: type, *, skip_if_builtin: bool = True
) -> tuple[str, str] | None:
    """Generate an import statement for a given type.

    !!! example

        ```python
        from conatus.utils.common_processing import generate_import_statement
        from conatus.runtime.variable import RuntimeVariable

        variable = RuntimeVariable("var", 0)
        import_statement = generate_import_statement(type(variable))
        assert (
            import_statement
            == ("conatus.runtime.variable", "RuntimeVariable")
        )
        ```

    Args:
        t (type): The type object to generate the import for.
        skip_if_builtin (bool): Whether to skip if the type is a built-in type.
            Defaults to `True`.

    Returns:
        str: The formatted import statement.
    """
    module = t.__module__
    qualname = t.__qualname__
    if skip_if_builtin and module == "builtins":
        return None
    return (module, qualname)


def extract_code_blocks(markdown_text: str) -> list[tuple[str, str]]:
    r"""Extracts all fenced code blocks from a Markdown-formatted LLM response.

    # Example

    ```python
    from conatus.utils.common_processing import extract_code_blocks

    # NOTE: This works with a triple-quoted string; we use single-quote
    # strings because of limitations of the documentation docstring parser.
    markdown_text = (
        "```python\n"
        "print(\"Hello, world!\")\n"
        "```\n"
        "```\n"
        "x = 1\n"
        "```\n"
    )
    code_blocks = extract_code_blocks(markdown_text)
    assert code_blocks == [
        ("python", 'print("Hello, world!")'),
        ("", 'x = 1'),
    ]
    ```

    Args:
        markdown_text (str): The Markdown content.

    Returns:
        A list of tuples where each tuple contains:
            (1) The language (empty string if unspecified)
            (2) The code block content
    """
    code_blocks: list[tuple[str, str]] = []

    # Regex for fenced code blocks
    fenced_pattern = re.compile(r"```(\w*)\n(.*?)```", re.DOTALL)

    for match in fenced_pattern.finditer(markdown_text):
        language, code = match.groups()
        code_blocks.append((language, code.strip()))

    return code_blocks
