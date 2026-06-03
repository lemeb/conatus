"""List a company's recent SEC filings as typed records.

The whole pipeline speaks *typed objects*, not JSON: `fetch_filings_page`
returns a non-serializable `HTML`, and `extract_filings` returns
non-serializable `list[Filing]`. The agent moves them between steps by
reference (`<<var:...>>`) — you'll see it in the trace.

    uv run python examples/edgar/list_filings.py
"""

# A @task body is intentionally empty — the agent supplies the implementation.
# pyright: reportReturnType=false
# mypy: disable-error-code="empty-body"

from conatus import task
from examples.edgar.edgar import Filing, extract_filings, fetch_filings_page

APPLE_CIK = "0000320193"


@task(
    actions=[fetch_filings_page, extract_filings],
    config={"preferred_model": "openai:gpt-5.5", "max_turns": 6},
)
def recent_filings(cik: str, form_type: str) -> list[Filing]:
    """List a company's recent SEC EDGAR filings.

    Recipe:
    1. Call `fetch_filings_page(cik, form_type)` to get the filing-list page
       (an HTML object). Pass it on by reference.
    2. Call `extract_filings(page)` on that HTML to get the typed `Filing`
       records.
    3. Terminate, returning those filings.

    Returns:
        The list of `Filing` records for the company's recent filings of the
            requested form type.
    """


if __name__ == "__main__":
    filings = recent_filings(APPLE_CIK, "10-K")
    print("\n=== Apple recent 10-K filings (typed records) ===")
    for f in filings:
        print(f"  {f.form_type:6} {f.filing_date}  {f.index_url}")
