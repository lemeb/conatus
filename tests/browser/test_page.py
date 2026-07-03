"""Tests for the Page class."""
# Ruff is confused by test fixtures
# ruff: noqa: F811

import pytest

from conatus_browser.browser.full import FullBrowser
from conatus_browser.browser.page import Page
from conatus_browser.browser.simple import SimpleBrowser
from conatus_common.run_async import run_async

from .fixtures import (  # noqa: F401
    HN_JOBS_HTML,
    full_browser,  # pyright: ignore[reportUnusedImport]
    impatient_browser,  # pyright: ignore[reportUnusedImport]
    test_example_com_title,
    test_example_com_url,
    test_hn_jobs_title,
    test_hn_jobs_url,
    test_url_with_inputs,
)

################################################################################
# PAGE MANAGEMENT TESTS
################################################################################


def test_browser_new_page(full_browser: FullBrowser) -> None:
    old_page = full_browser.current_page
    full_browser.current_context.new_page()
    assert full_browser.current_page is not None
    assert full_browser.current_page != old_page


def test_browser_new_page_manual(full_browser: FullBrowser) -> None:
    old_page = full_browser.current_page
    page = Page(full_browser.instance.contexts[0], full_browser.config)
    assert page.pw_page is not None
    assert page.pw_page != old_page.pw_page
    page.close()
    assert True


def test_browser_new_page_manual_without_instance_crashes() -> None:
    with pytest.raises(
        ValueError, match="Either `bc` or `config` must be provided if called"
    ):
        _ = Page()


################################################################################
# PAGE METHODS (ACTIONS, ESSENTIALLY)
################################################################################


def test_browser_movedown_up_wrong_args_or_name(
    impatient_browser: SimpleBrowser,
) -> None:
    with pytest.raises(ValueError, match=r"Invalid event: sideways."):
        impatient_browser.page.mouse_down_up(
            "sideways",  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
            x=0,
            y=0,
            wait_for_load=False,
        )

    with pytest.raises(
        ValueError, match="Both `x` and `y` must be provided, or neither"
    ):
        impatient_browser.page.mouse_down_up(
            "down", x=0, y=None, wait_for_load=False
        )
    with pytest.raises(
        ValueError,
        match="Either `start_x` and `start_y` must be provided, but not one of",
    ):
        impatient_browser.page.scroll_precise(
            delta_x=100,
            delta_y=100,
            start_x=100,
            start_y=None,
            wait_for_load=False,
        )
    with pytest.raises(
        ValueError,
        match=r"Cannot provide both `magnitude_px` \(200\) and"
        r" `magnitude_relative` \(0.5\)",
    ):
        _ = run_async(
            impatient_browser.page.scroll_async(
                direction="down",
                magnitude_px=200,
                magnitude_relative=0.5,
                wait_for_load=False,
            ),
            loop=impatient_browser.page.pw_page._loop,  # pyright: ignore[reportPrivateUsage, reportAny]
        )
    with pytest.raises(ValueError, match=r"Invalid direction: sideways."):
        impatient_browser.page.back_forward(
            direction="sideways",  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
            wait_for_load=False,
        )


def test_drag_no_path(
    impatient_browser: SimpleBrowser, caplog: pytest.LogCaptureFixture
) -> None:
    impatient_browser.page.drag(
        path=[],
        wait_for_load=False,
    )
    assert "Drag path is empty" in caplog.text


def test_keypress_faulty_args(
    impatient_browser: SimpleBrowser, caplog: pytest.LogCaptureFixture
) -> None:
    impatient_browser.page.keypress(
        keys=[],
        wait_for_load=False,
    )
    assert "Keypress keys are empty" in caplog.text
    with pytest.raises(
        ValueError, match="Only one key can be translated at a time"
    ):
        impatient_browser.page.keypress(
            keys=["a", "b"],
            wait_for_load=False,
        )


def test_no_wait_for_load(impatient_browser: SimpleBrowser) -> None:
    impatient_browser.page.mouse_down_up("down", x=0, y=0, wait_for_load=False)
    assert True
    impatient_browser.page.click(100, 100, wait_for_load=False)
    assert True
    impatient_browser.page.scroll_precise(100, 100, wait_for_load=False)
    impatient_browser.page.scroll(direction="down", wait_for_load=False)
    assert True
    impatient_browser.page.type("Hello, World!", wait_for_load=False)
    assert True
    impatient_browser.page.keypress([], wait_for_load=False)
    assert True
    impatient_browser.page.drag(
        path=[(100, 100), (200, 200)], wait_for_load=False
    )
    assert True
    impatient_browser.page.keypress(["a"], wait_for_load=False)
    assert True


def test_browser_current_page_goto(full_browser: FullBrowser) -> None:
    full_browser.current_page.goto(test_example_com_url)
    assert True
    full_browser.current_page.goto(test_url_with_inputs)
    assert True


def test_browser_scroll(full_browser: FullBrowser) -> None:
    full_browser.current_page.scroll(direction="down")
    assert True
    full_browser.current_page.scroll(direction="up", height=10)
    assert True
    full_browser.current_page.scroll(direction="left", height=10)
    assert True
    full_browser.current_page.scroll(direction="right", height=10)
    assert True
    with pytest.raises(ValueError, match="Invalid direction"):
        full_browser.current_page.scroll(direction="sideways")  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]


def test_browser_back_forward(
    impatient_browser: SimpleBrowser, caplog: pytest.LogCaptureFixture
) -> None:
    _ = impatient_browser.goto(test_example_com_url)
    assert True
    _ = impatient_browser.forward()
    assert "Cannot go forward: no next page." in caplog.text
    _ = impatient_browser.goto(test_hn_jobs_url)
    assert True
    assert impatient_browser.page_url == test_hn_jobs_url
    assert impatient_browser.page_title == test_hn_jobs_title
    _ = impatient_browser.back()
    assert impatient_browser.page_url == test_example_com_url
    assert impatient_browser.page_title == test_example_com_title
    _ = impatient_browser.forward()
    assert impatient_browser.page_url == test_hn_jobs_url
    assert impatient_browser.page_title == test_hn_jobs_title


################################################################################
# PAGE ATTRIBUTES TESTS
################################################################################


def test_full_browser_url_and_title(full_browser: FullBrowser) -> None:
    full_browser.current_page.goto(test_example_com_url)
    assert full_browser.current_page.url == test_example_com_url
    assert full_browser.current_page.title == test_example_com_title


################################################################################
# PAGE LOAD TESTS
################################################################################


def test_browser_soft_timeout(impatient_browser: SimpleBrowser) -> None:
    impatient_browser.b.config.page.soft_timeout = 0.01
    impatient_browser.b.config.page.time_delta = 0.001
    _ = impatient_browser.goto(f"file://{HN_JOBS_HTML}")
    impatient_browser.page.wait_for_load()
    assert True
