"""Compose the tasks — modularity.

Each `@task` is a self-contained, reusable unit. Because a task is just a typed
callable, you chain them with ordinary Python — no special orchestration layer:

    filings = recent_filings(cik, "10-K")     # Task A  (agent)
    latest  = filings[0]                       # plain Python
    doc     = primary_document(latest.index_url)  # Task B  (agent)

    uv run python examples/edgar/pipeline.py
"""

from examples.edgar.list_filings import APPLE_CIK, recent_filings
from examples.edgar.resolve_document import primary_document


def latest_10k_document(cik: str) -> tuple[str, str]:
    """Find a company's most recent 10-K and its primary document URL.

    Composes two independent agent tasks with plain Python control flow.

    Args:
        cik: The company's SEC CIK.

    Returns:
        A `(filing_date, primary_document_url)` tuple for the latest 10-K.
    """
    filings = recent_filings(cik, "10-K")  # Task A
    latest = filings[0]  # plain Python — pick the most recent
    docs = primary_document(latest.index_url)  # Task B
    url = docs[0] if docs else ""
    if url.startswith("/"):
        url = "https://www.sec.gov" + url
    return latest.filing_date, url


if __name__ == "__main__":
    date, doc_url = latest_10k_document(APPLE_CIK)
    print("\n=== Pipeline result ===")
    print(f"Apple's most recent 10-K was filed {date}.")
    print(f"Primary document: {doc_url}")
