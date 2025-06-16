"""Main hook for Mkdocs.

Some of this code comes from [Pydantic AI](https://github.com/pydantic/pydantic-ai/).
"""

# Not my fault if too many positional arguments are used.
# ruff: noqa: PLR0917

import re
from pathlib import Path

from mkdocs.config import Config
from mkdocs.structure.files import Files
from mkdocs.structure.pages import Page

DOCS_DIR = Path(__file__).parent.parent


def on_page_markdown(
    markdown: str, page: Page, config: Config, files: Files
) -> str:
    """Mkdocs hook.

    Args:
        markdown: The markdown to render.
        page: The page to render.
        config: The config to render.
        files: The files to render.

    Returns:
        The rendered markdown.
    """
    _ = page, config, files
    markdown = replace_uv_python_run(markdown)
    return render_examples(markdown)


def render_examples(markdown: str) -> str:
    """Render the examples in the docs.

    Args:
        markdown: The markdown to render.

    Returns:
        The rendered markdown.
    """
    return re.sub(r"^#! *docs/(.+)", sub_example, markdown, flags=re.MULTILINE)


def sub_example(m: re.Match[str]) -> str:
    """Sub the example in the docs.

    Args:
        m: The match to sub.

    Returns:
        The subbed example.
    """
    example_path = DOCS_DIR / m.group(1)
    content = example_path.read_text().strip()
    # remove leading docstring which duplicates what's in the docs page
    content = re.sub(
        r'^""".*?"""', "", content, count=1, flags=re.DOTALL
    ).strip()
    # remove any lines beginning with '# ruff:'
    content = re.sub(r"^# ruff:.*$", "", content, flags=re.MULTILINE)
    # remove any lines beginning with '# pyright:'
    content = re.sub(r"^# pyright:.*$", "", content, flags=re.MULTILINE)
    # remove any lines beginning with '# mypy:'
    return re.sub(r"^# mypy:.*$", "", content, flags=re.MULTILINE)


def replace_uv_python_run(markdown: str) -> str:
    """Replace the 'python/uv-run/uv-add' with the right commands.

    Args:
        markdown: The markdown to replace.

    Returns:
        The replaced markdown.
    """
    return re.sub(
        r"```bash\n(.*?)(python/uv[\- ]run|pip/uv[\- ]add|py-cli)(.+?)\n```",
        sub_run,
        markdown,
    )


def sub_run(m: re.Match[str]) -> str:
    """Properly format uv / pip commands.

    Args:
        m: The match to sub.

    Returns:
        The subbed run.
    """
    prefix = m.group(1)
    command = m.group(2)
    if "pip" in command:
        pip_base = "pip install"
        uv_base = "uv add"
    elif command == "py-cli":
        pip_base = ""
        uv_base = "uv run"
    else:
        pip_base = "python"
        uv_base = "uv run"
    suffix = m.group(3)
    return f"""\
=== "pip"

    ```bash
    {prefix}{pip_base}{suffix}
    ```

=== "uv"

    ```bash
    {prefix}{uv_base}{suffix}
    ```"""
