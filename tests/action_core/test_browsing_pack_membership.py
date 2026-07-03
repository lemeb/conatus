"""Tests that the browsing starter packs expose the expected actions."""

from conatus.actions.starter_packs import (
    browsing_actions,
    visible_browsing_actions,
)
from toolforge.starter_packs import convert_to_actions

_NEWLY_REGISTERED = {
    "browser_click_node",
    "list_clickable_nodes",
    "browser_page_html",
    "inspect_at",
}


def test_browsing_actions_registers_node_and_html_actions() -> None:
    names = {action.name for action in convert_to_actions(browsing_actions)}
    assert names >= _NEWLY_REGISTERED


def test_visible_browsing_actions_inherits_them() -> None:
    names = {
        action.name for action in convert_to_actions(visible_browsing_actions)
    }
    assert names >= _NEWLY_REGISTERED
    # visible swaps the browser-start action.
    assert "browser_start" not in names
    assert "browser_start_visible" in names
