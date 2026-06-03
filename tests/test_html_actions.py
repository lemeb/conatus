"""Tests for the html_select and get_text_from_list HTML actions."""

from bs4 import BeautifulSoup

from conatus.actions.preloaded.html_actions import (
    get_text_from_list,
    html_select,
)
from conatus.actions.preloaded.html_helpers import HTML, HTMLElements

_HTML_DOC = """
<html><body>
  <table class="results">
    <tr><td>Row
        one     cell</td><td>x</td></tr>
    <tr><td>Row two</td><td>y</td></tr>
  </table>
  <a class="external" href="https://example.com">link</a>
</body></html>
"""


def _doc() -> HTML:
    return HTML(soup=BeautifulSoup(_HTML_DOC, "html.parser"))


def test_html_select_supports_combinators() -> None:
    elements = html_select(html=_doc(), css_selector="table.results tr td")
    assert isinstance(elements, HTMLElements)
    # A descendant combinator reaches every cell (2 rows x 2 cells).
    assert get_text_from_list(elements=elements) == [
        "Row one cell",
        "x",
        "Row two",
        "y",
    ]


def test_html_select_nth_of_type() -> None:
    elements = html_select(
        html=_doc(), css_selector="table.results tr td:nth-of-type(1)"
    )
    assert get_text_from_list(elements=elements) == ["Row one cell", "Row two"]


def test_html_select_empty_match() -> None:
    elements = html_select(html=_doc(), css_selector="div#missing > span")
    assert list(elements.result_set) == []


def test_get_text_from_list_collapses_whitespace() -> None:
    elements = html_select(
        html=_doc(), css_selector="table.results tr td:nth-of-type(1)"
    )
    texts = get_text_from_list(elements=elements)
    # The first cell spans two lines with runs of spaces; they collapse to one.
    assert texts == ["Row one cell", "Row two"]
