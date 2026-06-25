"""Tests for drawing nodes in the browser."""
# Ruff is confused by test fixtures
# ruff: noqa: F811

import pytest

from conatus.actions.preloaded.browsing import (
    add_nodes_to_set,
    browser_click_node,
)
from conatus_browser.browser.full import FullBrowser
from conatus_browser.browser.post_processing.draw import (
    draw_boxes,
    draw_boxes_async,
    undraw_boxes,
)
from conatus_browser.browser.simple import SimpleBrowser
from conatus_common.run_async import run_async
from tests.browser.fixtures import (  # noqa: F401
    browser_with_hn_jobs_page,  # pyright: ignore[reportUnusedImport]
    full_browser,  # pyright: ignore[reportUnusedImport]
    simple_browser,  # pyright: ignore[reportUnusedImport]
)

################################################################################
# NODE DRAWING TESTS
################################################################################


def test_browser_draw_nodes(browser_with_hn_jobs_page: SimpleBrowser) -> None:
    assert len(browser_with_hn_jobs_page.page.last_step.input_click_nodes) == 58  # noqa: PLR2004


def test_browser_add_nodes_to_set(
    browser_with_hn_jobs_page: SimpleBrowser,
) -> None:
    new_set = add_nodes_to_set(
        browser_with_hn_jobs_page,
        node_ids={1, 2, 3},
    )
    assert len(new_set) == 3  # noqa: PLR2004
    new_new_set = add_nodes_to_set(
        browser_with_hn_jobs_page,
        node_ids={4, 5, 6},
        existing_set=new_set,
    )
    assert len(new_new_set) == 6  # noqa: PLR2004
    assert len(new_set) == 3  # noqa: PLR2004


def test_browser_click_node(browser_with_hn_jobs_page: SimpleBrowser) -> None:
    browser_click_node(
        browser_with_hn_jobs_page,
        node_id=7,
    )
    assert browser_with_hn_jobs_page.page_title == ("BODY")
    _ = browser_with_hn_jobs_page.back()
    assert browser_with_hn_jobs_page.page_title == ("jobs | Hacker News")


def test_page_draw(full_browser: FullBrowser) -> None:
    page = full_browser.current_page
    draw_boxes(page)
    undraw_boxes(full_browser.current_page)


def test_page_draw_simple_browser(simple_browser: SimpleBrowser) -> None:
    simple_browser.draw_boxes()
    simple_browser.undraw_boxes()


def test_page_draw_with_chaos(full_browser: FullBrowser) -> None:
    page = full_browser.current_page
    with pytest.raises(TimeoutError, match="We couldn't draw the nodes"):
        draw_boxes(page, chaos=True)


def test_draw_boxes_args(full_browser: FullBrowser) -> None:
    page = full_browser.current_page
    step = page.last_step
    with pytest.raises(
        ValueError, match="Either `page` or `step` must be provided, not both"
    ):
        run_async(draw_boxes_async(page, step=step), loop=page.pw_page._loop)  # type: ignore[call-overload] # pyright: ignore[reportPrivateUsage, reportCallIssue, reportUnknownArgumentType, reportArgumentType, reportAny]
    with pytest.raises(
        ValueError, match="Either `page` or `step` must be provided"
    ):
        run_async(draw_boxes_async(None, step=None), loop=page.pw_page._loop)  # type: ignore[call-overload] # pyright: ignore[reportPrivateUsage, reportCallIssue, reportUnknownArgumentType, reportArgumentType, reportAny]
