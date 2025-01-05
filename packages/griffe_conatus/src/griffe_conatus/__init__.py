"""Mkdocstrings extension to highlight Actions.

The structured is loosely based on the
[`griffe-pydantic`](https://github.com/mkdocstrings/griffe-pydantic) extension.
"""

from pathlib import Path

from .extension import ConatusExtension


def get_templates_path() -> Path:
    """Return the templates directory path."""
    return Path(__file__).parent / "templates"


__all__: list[str] = ["ConatusExtension", "get_templates_path"]
