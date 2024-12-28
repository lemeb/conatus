"""Standard Actions for HTML processing.

Note that these actions require `beautifulsoup4` and `lxml` to be installed.
If that's not the case, you can install them with:

"""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast, override

from bs4 import BeautifulSoup
from bs4.element import ResultSet, Tag

from conatus import action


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

    @staticmethod
    def view_slice(elements: "HTMLElements", start: int, end: int) -> str:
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
        max_index = len(elements.result_set) - 1
        start = max(0, min(start, max_index))
        end = max(0, min(end, start + max_elements, max_index))
        elements_slice = elements.result_set[start:end]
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

    @staticmethod
    def full_view(elements: "HTMLElements", nth_element: int = 0) -> str:
        """Get the full view of the nth element in the result set.

        (Actually, we still return only the first 1500 characters of the
        element.)

        Args:
            elements: The HTMLElements object.
            nth_element: The index of the element to get the full view of.

        Returns:
            The full view of the nth element in the result set.
        """
        return str(elements.result_set[nth_element])[:1500]


html_full_view = action(HTMLElements.full_view)
html_view_slice = action(HTMLElements.view_slice)


@action
def html_find_all(
    html: HTML,
    *,
    class_: str | None = None,
    href: str | None = None,
    id: str | None = None,  # noqa: A002
    name: str | None = None,
    tag: str | None = None,
    attrs_pairs: list[str] | None = None,
) -> HTMLElements:
    """Find all HTML elements that match the given criteria.

    Note that all the arguments are optional, and that if you pass a value,
    it WILL be used as a regex pattern. I repeat: it WILL be used as a regex
    pattern.

    Args:
        html: The HTML object.
        class_: The class of the elements to find.
        href: The href of the elements to find.
        id: The id of the elements to fin
        name: The name of the elements to find.
        tag: The tag of the elements to find.
        attrs_pairs: The attributes to find. These are pairs of attribute
            name and value.

    Returns:
        The HTML elements that match the given criteria.

    Raises:
        ValueError: If the number of elements in attrs_pairs is odd.
    """
    soup = html.soup
    criteria_dict: dict[str, str | re.Pattern[str]] = {}
    # Deconstruct the pairs into a dictionary.
    # Returns error if the number of elements is odd.
    if attrs_pairs is not None:
        if len(attrs_pairs) % 2 != 0:
            msg = "attrs_pairs must have an even number of elements"
            raise ValueError(msg)
        for i in range(0, len(attrs_pairs), 2):
            criteria_dict[attrs_pairs[i]] = attrs_pairs[i + 1]

    for criterion_name, criterion in zip(
        ["class", "href", "id", "name", "tag"],
        [class_, href, id, name, tag],
        strict=True,
    ):
        if criterion is not None:
            criteria_dict[criterion_name] = re.compile(criterion)
    result_set = soup.find_all(attrs=criteria_dict)
    return HTMLElements(result_set=result_set)


HTMLElementsAttributes = Literal["href", "id", "name", "tag", "class"]


@action
def get_attributes_from_list(
    elements: HTMLElements,
    attr: HTMLElementsAttributes,
) -> list[str | list[str] | None]:
    """Get the attributes from the list of elements.

    Args:
        elements: The list of elements.
        attr: The attribute to get from the elements, among the following:
            "href", "id", "name", "tag", "class".

    Returns:
        The list of attributes from the elements.
    """
    return [elem.get(attr) for elem in elements.result_set]
