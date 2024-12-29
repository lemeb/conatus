"""Standard Actions for HTML processing.

Note that these actions require `beautifulsoup4` and `lxml` to be installed.
If that's not the case, you can install them with:

"""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, cast, override

import httpx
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
    tag: str | None = None,
    attrs_pairs: list[str] | None = None,
    treat_as_regex: list[str] | None = None,
) -> HTMLElements:
    """Find all HTML elements that match the given criteria.

    Note that all the attributes arguments are optional. By default,
    we will match the exact value of the attribute. If you want to match
    a regex pattern, you need to pass the attribute name in the
    `treat_as_regex` argument.

    If you want to treat a value as a regex pattern, don't forget to add
    '^' and '$' at the beginning and end of the value.

    Args:
        html: The HTML object.
        class_: The class of the elements to find.
        href: The href of the elements to find.
        id: The id of the elements to fin
        tag: The tag (or name) of the elements to find.
        attrs_pairs: The attributes to find. These are pairs of attribute
            name and value.
        treat_as_regex: The attributes to treat as regex patterns.

    Returns:
        The HTML elements that match the given criteria.

    Raises:
        ValueError: If the number of elements in attrs_pairs is odd.
    """
    soup = html.soup
    kwargs: dict[str, re.Pattern[str] | str | None] = {
        "class_": class_,
        "href": href,
        "id": id,
        "name": tag,
    }
    # Deconstruct the pairs into a dictionary.
    # Returns error if the number of elements is odd.
    if attrs_pairs is not None:
        if len(attrs_pairs) % 2 != 0:
            msg = "attrs_pairs must have an even number of elements"
            raise ValueError(msg)
        for i in range(0, len(attrs_pairs), 2):
            kwargs[attrs_pairs[i]] = attrs_pairs[i + 1]

    if treat_as_regex is not None:
        for attr in treat_as_regex:
            if attr not in kwargs:
                # TODO(lemeb): Add logging for this fn # noqa: TD003
                print("WARNING: Attribute not found in kwargs")  # noqa: T201
            kwargs[attr] = re.compile(str(kwargs[attr]))

    # Remove None values from the kwargs
    for k in list(kwargs.keys()):
        if kwargs[k] is None:
            del kwargs[k]

    result_set = soup.find_all(recursive=True, limit=None, **kwargs)
    return HTMLElements(result_set=result_set)


HTMLElementsAttributes = Literal["href", "id", "tag", "class"]


@action
def get_attributes_from_list(
    elements: HTMLElements,
    attr: HTMLElementsAttributes,
) -> list[str | list[str] | None]:
    """Get the attributes from the list of elements.

    Args:
        elements: The list of elements.
        attr: The attribute to get from the elements, among the following:
            "href", "id", "tag", "class". for "name", use "tag" instead.

    Returns:
        The list of attributes from the elements.
    """
    return [elem.get(attr) for elem in elements.result_set]


@action
def get_html_from_url(url: str) -> HTML:
    """Get the HTML content from a URL.

    Args:
        url: The URL to get the HTML content from.

    Returns:
        The HTML object.
    """
    r = httpx.get(url)
    return HTML(soup=BeautifulSoup(r.text, "html.parser"), url=url)
