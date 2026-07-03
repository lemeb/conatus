"""Concrete browsing starter-pack instances (built on the toolforge engine)."""

from __future__ import annotations

from conatus.actions.preloaded.browsing import (
    browser_click,
    browser_click_node,
    browser_close,
    browser_cursor_position,
    browser_do_nothing,
    browser_drag,
    browser_get_page_title,
    browser_goto,
    browser_keypress,
    browser_mouse_move,
    browser_mousedown,
    browser_mouseup,
    browser_page_html,
    browser_scroll,
    browser_scroll_precise,
    browser_start,
    browser_start_visible,
    browser_type,
    inspect_at,
    list_clickable_nodes,
)
from toolforge.starter_packs import ActionStarterPack

simple_browsing_actions = ActionStarterPack(
    browser_start,
    browser_goto,
    browser_close,
    browser_click_node,
    browser_keypress,
    browser_scroll,
    browser_type,
)

browsing_actions = ActionStarterPack(
    browser_start,
    browser_goto,
    browser_close,
    browser_get_page_title,
    browser_page_html,
    browser_do_nothing,
    browser_click,
    browser_click_node,
    list_clickable_nodes,
    browser_drag,
    browser_keypress,
    browser_mouse_move,
    browser_mousedown,
    browser_mouseup,
    browser_scroll,
    browser_scroll_precise,
    browser_type,
    browser_cursor_position,
    inspect_at,
)
"""A starter pack of actions for browsing.

Here, the browser is what's called "headless", meaning that it is not
visible. You should use [`visible_browsing_actions`
][conatus.actions.starter_packs.visible_browsing_actions] if you want to
see a visible browser while the task is running.

This starter pack includes the following actions:

- [`browser_start`][conatus.actions.preloaded.browsing.browser_start]
- [`browser_goto`][conatus.actions.preloaded.browsing.browser_goto]
- [`browser_close`][conatus.actions.preloaded.browsing.browser_close]
- [`browser_get_page_title`
    ][conatus.actions.preloaded.browsing.browser_get_page_title]
- [`browser_page_html`][conatus.actions.preloaded.browsing.browser_page_html]
- [`browser_do_nothing`][conatus.actions.preloaded.browsing.browser_do_nothing]
- [`browser_click`][conatus.actions.preloaded.browsing.browser_click]
- [`browser_click_node`
    ][conatus.actions.preloaded.browsing.browser_click_node]
- [`list_clickable_nodes`
    ][conatus.actions.preloaded.browsing.list_clickable_nodes]
- [`browser_drag`][conatus.actions.preloaded.browsing.browser_drag]
- [`browser_keypress`][conatus.actions.preloaded.browsing.browser_keypress]
- [`browser_mouse_move`][conatus.actions.preloaded.browsing.browser_mouse_move]
- [`browser_mousedown`][conatus.actions.preloaded.browsing.browser_mousedown]
- [`browser_mouseup`][conatus.actions.preloaded.browsing.browser_mouseup]
- [`browser_scroll`][conatus.actions.preloaded.browsing.browser_scroll]
- [`browser_scroll_precise`
    ][conatus.actions.preloaded.browsing.browser_scroll_precise]
- [`browser_type`][conatus.actions.preloaded.browsing.browser_type]
- [`inspect_at`][conatus.actions.preloaded.browsing.inspect_at]
"""

visible_browsing_actions = (
    browsing_actions - browser_start + browser_start_visible
)
"""A starter pack of actions for browsing, but with the browser visible.

See [`browsing_actions`][conatus.actions.starter_packs.browsing_actions] for
more information.
"""
