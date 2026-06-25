"""Tests for add_nodes_to_set's tolerance of stale node ids."""
# Ruff is confused by test fixtures
# ruff: noqa: F811

from conatus.actions.preloaded.browsing import add_nodes_to_set
from conatus_browser.browser.simple import SimpleBrowser

from .fixtures import (
    browser_with_hn_jobs_page,  # noqa: F401 # pyright: ignore[reportUnusedImport]
)


def test_add_nodes_to_set_includes_valid_ids(
    browser_with_hn_jobs_page: SimpleBrowser,
) -> None:
    browser = browser_with_hn_jobs_page
    clickable = browser.page.last_step.clickable_elements
    valid_id = next(iter(clickable))
    result = add_nodes_to_set(browser=browser, node_ids={valid_id})
    assert result == {clickable[valid_id]}


def test_add_nodes_to_set_skips_stale_ids(
    browser_with_hn_jobs_page: SimpleBrowser,
) -> None:
    browser = browser_with_hn_jobs_page
    clickable = browser.page.last_step.clickable_elements
    valid_id = next(iter(clickable))
    stale_id = max(clickable) + 999
    # Must not raise KeyError; the stale id is dropped, the valid one kept.
    result = add_nodes_to_set(browser=browser, node_ids={valid_id, stale_id})
    assert result == {clickable[valid_id]}
