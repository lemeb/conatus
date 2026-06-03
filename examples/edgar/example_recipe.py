"""A conatus-generated recipe (real output of `Recipe.to_code`).

The agent ran the document-resolution task
(`examples/edgar/resolve_document.py`) once and conatus compiled the
by-reference tool-call chain into the standalone function below. The body is
**verbatim** generator output — the only post-processing is `ruff format` +
`ruff check --fix` (the project's own formatter), as you'd run on any generated
code. No logic was edited.

It runs with **no LLM**: import it and call `primary_document(url)`.
"""

# Generated code keeps the generator's shape: assign-then-return (one named line
# per SOP step) and no return annotation. Both are intentional, not lint debt.
# ruff: noqa: ANN201, RET504, DOC201
# Generator output: the compiled function has no return annotation by design.
# mypy: disable-error-code="no-untyped-def"

from conatus.actions.preloaded.html_actions import (
    get_attributes_from_list,
    html_find_all,
)
from examples.edgar.edgar import fetch_html


def primary_document(index_url: str):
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
    """
    # Step 1
    page = fetch_html(index_url)
    elements = html_find_all(page, href="^/ix", treat_as_regex=["href"])
    result = get_attributes_from_list(elements, attr="href")
    return result
