"""Standard Actions for HTML processing.

Note that these actions require `httpx` on top of `beautifulsoup4` (which
`conatus_actions` always installs). `httpx` ships with the `html` extra:

```bash
uv add 'conatus_actions[html]'
# or: pip install 'conatus_actions[html]'
```

(The `conatus` umbrella package already depends on `conatus_actions[html]`,
so if you installed `conatus` you have everything you need.)
"""
# pyright: reportPrivateUsage=false

import re
from typing import Literal

try:
    import httpx
    from bs4 import BeautifulSoup
except ImportError as e:  # pragma: no cover
    from conatus_common.errors import MissingDependencyError

    msg = (
        "You need to install `httpx` and `beautifulsoup4` to use html actions."
        "\nYou can install them with the `conatus_actions[html]` extra:\n"
        "- with pip: `pip install 'conatus_actions[html]'`\n"
        "- with uv: `uv add 'conatus_actions[html]'`"
    )
    raise MissingDependencyError(msg) from e

from toolslurp.decorators import action

from conatus_actions.html_helpers import HTML, HTMLElements


@action
def html_full_view(elements: "HTMLElements", nth_element: int = 0) -> str:
    """Get the full view of the nth element in the result set.

    (Actually, we still return only the first 1500 characters of the
    element.)

    Args:
        elements (HTMLElements): The HTMLElements object.
        nth_element (int): The index of the element to get the full view of.

    Returns:
        (str): The full view of the nth element in the result set.
    """
    return elements._full_view(nth_element)  # noqa: SLF001


@action
def html_view_slice(
    elements: HTMLElements,
    start: int,
    end: int,
) -> str:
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
    return elements._view_slice(start, end)  # noqa: SLF001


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
    """Read one attribute off each element.

    The attribute counterpart to [`get_text_from_list`
    ][conatus_actions.html_actions.get_text_from_list] (which reads
    visible text); use this to pull `href`s off anchors, element `id`s, etc.

    Args:
        elements: The elements to read from.
        attr: Which attribute to read: `"href"`, `"id"`, `"tag"`, or `"class"`.
            Use `"tag"` for the element's name.

    Returns:
        One entry per element: the attribute value (`str`), a list of values
            for multi-valued attributes like `class`, or `None` when the
            element lacks the attribute.
    """
    return [elem.get(attr) for elem in elements.result_set]


@action
def get_text_from_list(elements: HTMLElements) -> list[str]:
    """Get the visible text of each element in the list.

    The text-content counterpart to `get_attributes_from_list` (which only
    returns attributes like href/id/class). Use this to pull titles, labels,
    cell values, etc.

    Args:
        elements: The list of elements.

    Returns:
        One whitespace-collapsed text string per element (internal runs of
            whitespace, including newlines, become a single space).
    """
    return [
        " ".join(elem.get_text(" ", strip=True).split())
        for elem in elements.result_set
    ]


@action
def html_select(html: HTML, css_selector: str) -> HTMLElements:
    """Find all elements matching a CSS selector.

    Args:
        html: The HTML object.
        css_selector: A CSS selector, e.g. `"a.external"`, `"div#main > p"`,
            `"table.results tr td:nth-of-type(2)"`.

    Returns:
        The matching elements (empty if none match).
    """
    result_set = html.soup.select(  # pyright: ignore[reportUnknownMemberType]
        css_selector
    )
    return HTMLElements(result_set=result_set)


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
