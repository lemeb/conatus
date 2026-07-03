"""Helper classes for HTML processing.

We separate the helper classes from the actions to clarify the API.
"""

import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import cast

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]

try:
    from bs4 import BeautifulSoup, ResultSet, Tag
except ImportError as e:  # pragma: no cover
    from conatus_common.errors import MissingDependencyError

    msg = (
        "You need to install `httpx` and `beautifulsoup4` to use html actions."
        "\nYou can install them with the `conatus_actions[html]` extra:\n"
        "- with pip: `pip install 'conatus_actions[html]'`\n"
        "- with uv: `uv add 'conatus_actions[html]'`"
    )
    raise MissingDependencyError(msg) from e


@dataclass
class HTML:
    """HTML object."""

    soup: BeautifulSoup
    url: str | None = None
    is_file: bool = False
    hash: str | None = None

    def repr_html_body(self) -> str:
        """Get a preview of the HTML body.

        We return the first 500 characters of the HTML body.

        Returns:
            A preview of the HTML body.
        """
        html_body = self.soup.body
        if html_body is None:
            return "No body found"
        # Remove SVG elements for clarity
        for svg in html_body.find_all("svg"):  # pyright: ignore[reportAny]
            cast("Tag", svg).decompose()
        return html_body.prettify()[:500]

    @staticmethod
    def from_file(file_path: str, *, encoding: str = "utf-8") -> "HTML":
        """Create an HTML object from a file.

        Args:
            file_path: The path to the file.
            encoding: The encoding of the file. Default is "utf-8".

        Returns:
            The HTML object.
        """
        with Path(file_path).open(encoding=encoding) as file:
            html_content = file.read()
        soup = BeautifulSoup(html_content, "html.parser")
        hsh = hashlib.sha256(html_content.encode()).hexdigest()[:10]
        return HTML(soup=soup, url=file_path, is_file=True, hash=hsh)

    @override
    def __repr__(self) -> str:
        """Get the string representation of the HTML object.

        Returns:
            The string representation of the HTML object.
        """
        url = self.url if not self.is_file else f"file://{self.url}"
        return (
            f"HTML(url={url}, hash={self.hash}, soup={self.repr_html_body()})"
        )

    @override
    def __str__(self) -> str:
        """Get the string representation of the HTML object.

        Returns:
            The string representation of the HTML object.
        """
        url = self.url if not self.is_file else f"file://{self.url}"
        return (
            f"HTML(url={url}, hash={self.hash}, soup={self.repr_html_body()})"
        )


@dataclass
class HTMLElements:
    """HTML elements. Not quite a list."""

    result_set: ResultSet[Tag]

    @override
    def __str__(self) -> str:
        """Get the string representation of the HTMLElements object.

        Returns:
            The string representation of the HTMLElements object.
        """
        preview_limit = 15
        length_set = len(self.result_set)
        preview_head = [
            str(elem)[:100] for elem in self.result_set[:preview_limit]
        ]
        return (
            f"HTMLElements(length={length_set},"
            f" preview_limit={preview_limit},"
            f" preview_head={preview_head})"
        )

    @override
    def __repr__(self) -> str:
        """Get the string representation of the HTMLElements object.

        Returns:
            The string representation of the HTMLElements object.
        """
        return str(self)

    def _view_slice(self, start: int, end: int) -> str:
        """Get a slice of the HTMLElements object.

        Don't worry about going out of bounds. We'll handle it.

        We enforce a maximum of 100 characters per element, and a maximum
        of 30 elements at a time, with a total of 500 characters.

        Args:
            elements: The HTMLElements object.
            start: The start index.
            end: The end index.

        Returns:
            The slice of the HTMLElements object.
        """
        max_elements = 30
        max_chars_per_element = 100
        max_chars_total = 500
        max_index = len(self.result_set) - 1
        start = max(0, min(start, max_index))
        end = max(0, min(end, start + max_elements, max_index))
        elements_slice = self.result_set[start:end]
        candidate_str = (
            "(limited to 30 elements)\n" if (end - start) > max_elements else ""
        )
        candidate_str += "\n".join(
            str(elem)[:max_chars_per_element]
            + (
                "... (element truncated)"
                if len(str(elem)) > max_chars_per_element
                else ""
            )
            for elem in elements_slice
        )
        if len(candidate_str) > max_chars_total:
            return candidate_str[:max_chars_total] + "... (response truncated)"
        return candidate_str

    def _full_view(self, nth_element: int = 0) -> str:
        return str(self.result_set[nth_element])[:1500]
