import os
from pathlib import Path

import pytest

from conatus.utils.browser.browser import Browser, get_input_click_nodes

headless_browser = Browser(headless=True, soft_timeout=3, time_delta=0.1)
test_url = "https://example.com//"
pw_page_box = headless_browser.pw_page


def test_context_shenanigans() -> None:
    with pytest.raises(ValueError, match="Context is not initialized"):
        headless_browser._init_circumvention_measures()


def test_browser_open_close() -> None:
    headless_browser.start()
    assert headless_browser.active
    headless_browser.goto(test_url)


def test_browser_start_again() -> None:
    headless_browser.start()


def test_browser_draw() -> None:
    assert headless_browser.page_info
    all_nodes = get_input_click_nodes(headless_browser.page_info)
    headless_browser.draw_nodes(all_nodes)


def test_browser_scroll() -> None:
    headless_browser.scroll(direction="down")


def test_browser_bad_scroll() -> None:
    with pytest.raises(ValueError, match="Invalid direction"):
        headless_browser.scroll(direction="sideways")


def test_browser_goto_replay_no_run_folder() -> None:
    os.environ["CONATUS_MODE"] = "replay"
    with pytest.raises(ValueError, match="Runs folder"):
        headless_browser.goto(test_url)


def test_browser_goto_replay() -> None:
    os.environ["CONATUS_MODE"] = "replay"
    os.environ["RUNS_FOLDER"] = str(Path(__file__).parent / "tmp")
    os.environ["RUN_ID"] = "test"
    headless_browser.goto(test_url)


def test_pw_shenanigans() -> None:
    pw_page = headless_browser.pw_page
    headless_browser.pw_page = None
    with pytest.raises(ValueError, match="Page is not initialized"):
        headless_browser.goto(test_url)
    headless_browser.pw_page = pw_page


def test_cdp_shenanigans() -> None:
    assert headless_browser.pw_page is not None
    headless_browser.cdp_client = None
    with pytest.raises(ValueError, match="CDP Client is not initialized"):
        headless_browser._check_active_cdp_client()


def test_browser_close() -> None:
    headless_browser.close()
    assert not headless_browser.active
