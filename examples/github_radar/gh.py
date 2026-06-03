"""Typed actions and records for GitHub release intelligence.

Mirrors the structure of `examples/edgar/edgar.py`: domain actions live in their
own module (so they're recipe-retrievable and pass by reference cleanly), and
return typed domain objects (`HTML`, `list[Release]`) rather than JSON.
"""

from dataclasses import dataclass

import httpx
from bs4 import BeautifulSoup

from conatus import action
from conatus.actions.preloaded.html_actions import (
    get_attributes_from_list,
    get_text_from_list,
    html_select,
)
from conatus.actions.preloaded.html_helpers import HTML

_UA = {"User-Agent": "Mozilla/5.0 (release-radar probe) lemeb@icloud.com"}


@dataclass(frozen=True)
class Release:
    """One release of a project — an audit-ready record."""

    tag: str
    date: str
    url: str


def _parse(page: HTML) -> list[Release]:
    """Pure parse of a GitHub releases page (no I/O — easy to unit test).

    Returns:
        One `Release` per unique release tag, in page order.
    """
    tag_links = html_select(page, "section a[href*='/releases/tag/']")
    tags = get_text_from_list(tag_links)
    hrefs = get_attributes_from_list(tag_links, attr="href")

    # get_attributes_from_list only supports href/id/tag/class — the
    # "datetime" attribute isn't expressible through it, so read it raw.
    date_els = html_select(page, "section relative-time")
    dates = [str(el.get("datetime", ""))[:10] for el in date_els.result_set]

    out: list[Release] = []
    seen: set[str] = set()
    for i, tag in enumerate(tags):
        if not tag or tag in seen:
            continue
        seen.add(tag)
        raw_href = hrefs[i]
        href = raw_href if isinstance(raw_href, str) else ""
        url = href if href.startswith("http") else f"https://github.com{href}"
        date = dates[i] if i < len(dates) else ""
        out.append(Release(tag=tag, date=date, url=url))
    return out


@action
def fetch_releases_page(repo: str) -> HTML:
    """Fetch a GitHub project's releases page as an HTML document.

    Args:
        repo: The "owner/name" slug, e.g. "microsoft/playwright".

    Returns:
        The releases page as a conatus HTML object (non-serializable; flows to
            later actions by reference).
    """
    r = httpx.get(
        f"https://github.com/{repo}/releases",
        headers=_UA,
        follow_redirects=True,
        timeout=20.0,
    )
    _ = r.raise_for_status()
    return HTML(soup=BeautifulSoup(r.text, "html.parser"), url=str(r.url))


@action
def extract_releases(page: HTML) -> list[Release]:
    """Extract the recent releases from a GitHub releases page.

    Args:
        page: The releases page (from `fetch_releases_page`).

    Returns:
        One `Release` per release section (non-serializable typed records,
            returned by reference).
    """
    return _parse(page)
