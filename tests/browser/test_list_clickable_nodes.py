"""Tests for the list_clickable_nodes readable node table."""
# Ruff is confused by test fixtures
# ruff: noqa: F811

from conatus.actions.preloaded.browsing import list_clickable_nodes
from conatus_browser.browser.simple import SimpleBrowser

from .fixtures import (
    browser_with_hn_jobs_page,  # noqa: F401 # pyright: ignore[reportUnusedImport]
)


def test_lists_every_clickable_node_by_default(
    browser_with_hn_jobs_page: SimpleBrowser,
) -> None:
    browser = browser_with_hn_jobs_page
    clickable = browser.page.last_step.clickable_elements
    assert clickable  # the fixture page has clickable nodes
    result = list_clickable_nodes(browser=browser)
    assert f"{len(clickable)} clickable nodes" in result
    # Every id is present in the table and matches add_nodes_to_set ids.
    for node_id in clickable:
        assert f"[{node_id}]" in result


def test_does_not_leak_the_class_attribute(
    browser_with_hn_jobs_page: SimpleBrowser,
) -> None:
    # The old `class_` filter was dead (the real key is `class_name`), so the
    # class attribute leaked into every row. It must not anymore.
    result = list_clickable_nodes(browser=browser_with_hn_jobs_page)
    assert "class_name=" not in result


def test_min_text_length_is_opt_in_filter(
    browser_with_hn_jobs_page: SimpleBrowser,
) -> None:
    browser = browser_with_hn_jobs_page
    # An absurd threshold filters everything out (proving it is opt-in and the
    # default of 0 keeps all nodes).
    filtered = list_clickable_nodes(browser=browser, min_text_length=100_000)
    assert "no clickable nodes" in filtered
