"""Resolve the primary document inside a filing, by node.

A filing's index page lists many documents: the 10-K itself plus a pile of
exhibits (EX-4.1, EX-21.1, ...). We want *the* primary document. The tell:
EDGAR links the primary document through its inline-XBRL viewer, so its href
starts with `/ix?doc=`, while every exhibit is a plain `/Archives/...` link.

The agent resolves that node entirely by reference: it fetches the page (a
non-serializable `HTML`), narrows to the matching anchors (a non-serializable
`HTMLElements`), and reads the href off them — never serializing the document.

    uv run python examples/edgar/resolve_document.py
"""

# pyright: reportReturnType=false
# mypy: disable-error-code="empty-body"

from conatus import task
from conatus.actions.preloaded.html_actions import (
    get_attributes_from_list,
    html_find_all,
)
from examples.edgar.edgar import fetch_html

# Apple's latest 10-K filing index page.
LATEST_10K_INDEX = (
    "https://www.sec.gov/Archives/edgar/data/320193/"
    "000032019325000079/0000320193-25-000079-index.htm"
)


@task(
    actions=[fetch_html, html_find_all, get_attributes_from_list],
    config={"preferred_model": "openai:gpt-5.5", "max_turns": 6},
)
def primary_document(index_url: str) -> list[str]:
    """Find the primary document of an SEC filing from its index page.

    Recipe:
    1. Call `fetch_html(index_url)` to get the filing index page (an HTML
       object). Pass it on by reference.
    2. The primary document is the only anchor whose href starts with `/ix`
       (the inline-XBRL viewer); the exhibits are plain `/Archives/...` links.
       Call `html_find_all(page, href='^/ix', treat_as_regex=['href'])` to
       resolve that node, passing the page by reference.
    3. Call `get_attributes_from_list(..., attr='href')` to read the href.
    4. Terminate, returning the resulting URL(s).

    Returns:
        The href(s) of the filing's primary document.
    """


if __name__ == "__main__":
    docs = primary_document(LATEST_10K_INDEX)
    print("\n=== Primary document of Apple's latest 10-K ===")
    for d in docs:
        url = f"https://www.sec.gov{d}" if str(d).startswith("/") else str(d)
        print(f"  {url}")
