"""Test the interaction between the browser and the actions."""
# Ruff is confused by test fixtures
# ruff: noqa: F811

import logging

import pytest

from conatus.actions.preloaded.browsing import (
    browser_click,
    browser_do_nothing,
    browser_drag,
    browser_get_page_title,
    browser_goto,
    browser_keypress,
    browser_mouse_move,
    browser_mousedown,
    browser_mouseup,
    browser_scroll,
    browser_scroll_precise,
    browser_type,
)
from conatus.models.inputs_outputs.tool_calls import AIToolCall
from conatus.runtime.runtime import Runtime
from conatus_browser.browser.simple import SimpleBrowser

from .fixtures import (
    browser,  # noqa: F401 # pyright: ignore[reportUnusedImport]
    browser_from_action_with_url,  # noqa: F401 # pyright: ignore[reportUnusedImport]
    impatient_browser,  # noqa: F401 # pyright: ignore[reportUnusedImport]
    test_example_com_title,
    test_example_com_url,
)

logger = logging.getLogger("conatus")


@pytest.fixture
def runtime_with_browser(browser: SimpleBrowser) -> Runtime:
    browser.b.config.page.stability_threshold = 0.01
    browser.b.config.page.time_delta = 0.001
    browser.b.config.page.soft_timeout = 0.01

    return Runtime(
        starting_variables={"browser": browser},
        actions=[browser_do_nothing, browser_goto],  # type: ignore[arg-type]
    )


def test_browser_runtime_instructions(runtime_with_browser: Runtime) -> None:
    instruction0 = AIToolCall(
        name="browser_do_nothing",
        returned_arguments={"browser": "<<var:browser>>"},
    )
    assert (
        len(runtime_with_browser.variables["browser"].value_repr_history) == 1
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[], tool_calls=[instruction0]
    )
    assert success
    assert len(
        runtime_with_browser.variables["browser"].value_repr_history
    ) == (1 + 1)

    # Assert that the screenshots are the same (because it's about:blank)
    assert (
        runtime_with_browser.variables["browser"].value_repr_history[0][1][1]
        == runtime_with_browser.variables["browser"].value_repr_history[1][1][1]
    )
    instruction1 = AIToolCall(
        name="browser_goto",
        returned_arguments={
            "browser": "<<var:browser>>",
            "url": test_example_com_url,
            "return": "browser",
        },
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[], tool_calls=[instruction1]
    )

    # And now that we go on the web, the screenshot should be different
    assert success
    assert (
        runtime_with_browser.variables["browser"].value_repr_history[1][1][1]
        != runtime_with_browser.variables["browser"].value_repr_history[2][1][1]
    )


def test_browser_do_nothing(impatient_browser: SimpleBrowser) -> None:
    _ = browser_do_nothing(impatient_browser, seconds=0.001)


def test_browser_goto(impatient_browser: SimpleBrowser) -> None:
    _ = browser_goto(impatient_browser, test_example_com_url)


def test_browser_try_actions(impatient_browser: SimpleBrowser) -> None:
    logger.debug("The browser has finished initializing")
    for button in ("left", "middle", "right"):
        for click_count in (1, 2, 3):
            browser_click(
                impatient_browser,
                x=100,
                y=100,
                button=button,
                click_count=click_count,
            )
        browser_mousedown(impatient_browser, x=100, y=100, button=button)
        browser_mouseup(impatient_browser, x=100, y=100, button=button)
    browser_drag(impatient_browser, path=[(100, 100), (200, 200), (300, 300)])
    browser_mouse_move(impatient_browser, x=100, y=100)
    browser_keypress(impatient_browser, keys=["ENTER"])
    browser_scroll(impatient_browser, direction="down", magnitude_px=100)
    browser_scroll_precise(impatient_browser, delta_x=100, delta_y=100)
    browser_type(impatient_browser, text="Hello, World!")


def test_browser_get_page_title(impatient_browser: SimpleBrowser) -> None:
    browser_goto(impatient_browser, test_example_com_url)
    assert browser_get_page_title(impatient_browser) == test_example_com_title


################################################################################
# RUNTIME REPRESENTATION TESTS
################################################################################


def test_browser_llm_image_representation(
    browser_from_action_with_url: SimpleBrowser,
) -> None:
    llm_txt_repr, llm_img_repr = browser_from_action_with_url.llm_image_repr()
    assert llm_txt_repr == (
        f"SimpleBrowser(url={test_example_com_url}, "
        f"title='{test_example_com_title}')"
    )
    assert isinstance(llm_img_repr, str)
