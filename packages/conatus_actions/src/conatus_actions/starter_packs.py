"""Concrete browsing starter-pack instances (built on the toolslurp engine)."""

from __future__ import annotations

from toolslurp.starter_packs import ActionStarterPack

from conatus_actions.browsing import (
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
][conatus_actions.starter_packs.visible_browsing_actions] if you want to
see a visible browser while the task is running.

This starter pack includes the following actions:

- [`browser_start`][conatus_actions.browsing.browser_start]
- [`browser_goto`][conatus_actions.browsing.browser_goto]
- [`browser_close`][conatus_actions.browsing.browser_close]
- [`browser_get_page_title`
    ][conatus_actions.browsing.browser_get_page_title]
- [`browser_page_html`][conatus_actions.browsing.browser_page_html]
- [`browser_do_nothing`][conatus_actions.browsing.browser_do_nothing]
- [`browser_click`][conatus_actions.browsing.browser_click]
- [`browser_click_node`
    ][conatus_actions.browsing.browser_click_node]
- [`list_clickable_nodes`
    ][conatus_actions.browsing.list_clickable_nodes]
- [`browser_drag`][conatus_actions.browsing.browser_drag]
- [`browser_keypress`][conatus_actions.browsing.browser_keypress]
- [`browser_mouse_move`][conatus_actions.browsing.browser_mouse_move]
- [`browser_mousedown`][conatus_actions.browsing.browser_mousedown]
- [`browser_mouseup`][conatus_actions.browsing.browser_mouseup]
- [`browser_scroll`][conatus_actions.browsing.browser_scroll]
- [`browser_scroll_precise`
    ][conatus_actions.browsing.browser_scroll_precise]
- [`browser_type`][conatus_actions.browsing.browser_type]
- [`inspect_at`][conatus_actions.browsing.inspect_at]
"""

visible_browsing_actions = (
    browsing_actions - browser_start + browser_start_visible
)
"""A starter pack of actions for browsing, but with the browser visible.

See [`browsing_actions`][conatus_actions.starter_packs.browsing_actions] for
more information.
"""
