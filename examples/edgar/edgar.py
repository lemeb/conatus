"""Typed actions and records for scraping SEC EDGAR.

EDGAR is a good example of pulling audit-ready structured data off a real
regulatory website with no API contract to lean on. The actions here return
*typed domain objects* (`HTML`, `list[Filing]`) rather than JSON blobs, so the
agent passes them between steps by reference.

EDGAR requires a descriptive User-Agent with a contact; see
https://www.sec.gov/os/webmaster-faq#developers
"""

from __future__ import annotations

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

# EDGAR blocks requests without a descriptive UA. Put a real contact here.
EDGAR_USER_AGENT = "conatus examples lemeb@icloud.com"
EDGAR_BASE = "https://www.sec.gov"


@dataclass(frozen=True)
class Filing:
    """One row of a company's EDGAR filing list — an audit-ready record."""

    form_type: str
    """The form type, e.g. "10-K"."""

    description: str
    """EDGAR's human description of the filing."""

    filing_date: str
    """The filing date, ISO (YYYY-MM-DD)."""

    index_url: str
    """Absolute URL of the filing's index page (lists the documents)."""


def _get(url: str) -> HTML:
    """Fetch a URL with the EDGAR UA and wrap it as a conatus HTML object.

    Args:
        url: The absolute URL to fetch.

    Returns:
        The fetched page as a conatus HTML object.
    """
    r = httpx.get(
        url,
        headers={"User-Agent": EDGAR_USER_AGENT},
        follow_redirects=True,
        timeout=20.0,
    )
    _ = r.raise_for_status()
    return HTML(soup=BeautifulSoup(r.text, "html.parser"), url=str(r.url))


def filings_page(cik: str, form_type: str = "10-K") -> HTML:
    """Fetch a company's EDGAR filing-list page (plain function, no @action).

    Args:
        cik: The company's SEC CIK (zero-padded is fine, e.g. "0000320193").
        form_type: The filing form type to list, e.g. "10-K" or "8-K".

    Returns:
        The filing-list page as a conatus HTML object.
    """
    url = (
        f"{EDGAR_BASE}/cgi-bin/browse-edgar?action=getcompany&CIK={cik}"
        f"&type={form_type}&dateb=&owner=include&count=20"
    )
    return _get(url)


@action
def fetch_filings_page(cik: str, form_type: str = "10-K") -> HTML:
    """Fetch a company's EDGAR filing list as an HTML document.

    Args:
        cik: The company's SEC CIK (zero-padded is fine, e.g. "0000320193"
            for Apple).
        form_type: The filing form type to list, e.g. "10-K" or "8-K".

    Returns:
        The filing-list page as a conatus HTML object (non-serializable; it
            flows to later actions by reference).
    """
    return filings_page(cik, form_type)


@action
def fetch_html(url: str) -> HTML:
    """Fetch any EDGAR URL as an HTML document (used to drill into a filing).

    Args:
        url: The URL to fetch (absolute, or an EDGAR-relative path).

    Returns:
        The page as a conatus HTML object.
    """
    if url.startswith("/"):
        url = EDGAR_BASE + url
    return _get(url)


def parse_filings(page: HTML) -> list[Filing]:
    """Parse a filing-list page into typed records (no I/O — easy to test).

    This is the showcase for conatus' typed HTML actions: instead of poking at
    raw BeautifulSoup nodes, it composes `html_select` with `get_text_from_list`
    and `get_attributes_from_list` to pull whole columns at once. EDGAR's
    results live in `table.tableFile2`; header cells are `<th>`, so the
    `td:nth-of-type(N)` selectors match data rows only, and each row's
    "Documents" link is the lone anchor whose href contains `-index`.

    Args:
        page: The filing-list page (a conatus HTML object).

    Returns:
        One `Filing` per row of EDGAR's results table.
    """
    form_types = get_text_from_list(
        html_select(
            html=page, css_selector="table.tableFile2 tr td:nth-of-type(1)"
        )
    )
    descriptions = get_text_from_list(
        html_select(
            html=page, css_selector="table.tableFile2 tr td:nth-of-type(3)"
        )
    )
    filing_dates = get_text_from_list(
        html_select(
            html=page, css_selector="table.tableFile2 tr td:nth-of-type(4)"
        )
    )
    hrefs = get_attributes_from_list(
        elements=html_select(
            html=page, css_selector="table.tableFile2 a[href*='-index']"
        ),
        attr="href",
    )
    filings: list[Filing] = []
    for form_type, description, filing_date, href in zip(
        form_types, descriptions, filing_dates, hrefs, strict=False
    ):
        index_url = href if isinstance(href, str) else ""
        if index_url.startswith("/"):
            index_url = EDGAR_BASE + index_url
        filings.append(
            Filing(
                form_type=form_type,
                description=description,
                filing_date=filing_date,
                index_url=index_url,
            )
        )
    return filings


@action
def extract_filings(page: HTML) -> list[Filing]:
    """Extract the filing rows from a company's EDGAR filing-list page.

    Args:
        page: The filing-list page (from `fetch_filings_page`).

    Returns:
        One `Filing` per row of EDGAR's results table (non-serializable typed
            records, returned by reference).
    """
    return parse_filings(page)
