"""Standard Actions for HTML processing.

Note that these actions require `beautifulsoup4` and `lxml` to be installed.
If that's not the case, you can install them with:

"""

import re
from dataclasses import dataclass

from bs4 import BeautifulSoup
from bs4.element import ResultSet, Tag

from conatus import action


@dataclass
class HTML:
    """HTML object."""

    soup: BeautifulSoup


@dataclass
class HTMLElements:
    """HTML elements. Not quite a list."""

    result_set: ResultSet[Tag]


@action
def html_find_all(
    html: HTML,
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
