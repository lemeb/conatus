import logging
import os
from pathlib import Path
from typing import TYPE_CHECKING, cast

import pytest
from dotenv import load_dotenv

from conatus.actions.preloaded.browsing import (
    browser_click,
    browser_close,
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
    browser_start,
    browser_type,
)
from conatus.models.inputs_outputs.tool_calls import AIToolCall
from conatus.runtime.runtime import Runtime
from conatus.utils.browser.config import BrowserConfig
from conatus.utils.browser.context import BrowserContext
from conatus.utils.browser.full import (
    FullBrowser,
    get_or_create_playwright_instance,
)
from conatus.utils.browser.page import Page
from conatus.utils.browser.post_processing.draw import (
    draw_boxes,
    undraw_boxes,
)
from conatus.utils.browser.post_processing.screenshot import get_img_screenshot
from conatus.utils.browser.simple import SimpleBrowser
from conatus.utils.browser.step import Step
from conatus.utils.run_async import run_async

from .utils import recurring_writer

if TYPE_CHECKING:
    import asyncio

logger = logging.getLogger("conatus")

_ = load_dotenv()

TESTS_FOLDER = Path(__file__).parent
LISTENER_HTML = TESTS_FOLDER / "fixtures" / "listener.html"
EXAMPLE_COM_HTML: Path = TESTS_FOLDER / "fixtures" / "example_com.html"
HN_JOBS_HTML: Path = TESTS_FOLDER / "fixtures" / "hn_jobs.html"

test_url = f"file://{EXAMPLE_COM_HTML}"
test_url_title = "Example Domain"
test_url_with_inputs = "https://inputtypes.com/"


########################
# ACTIONS TESTS
########################


@pytest.fixture
def browser_from_action() -> SimpleBrowser:
    return browser_start(headless=True)


@pytest.fixture
def browser_from_action_with_url() -> SimpleBrowser:
    return browser_start(headless=True, url=test_url)


@pytest.fixture
def browser_with_nodes() -> SimpleBrowser:
    return SimpleBrowser(config={"step": {"draw_boxes": True}})


@pytest.fixture
def impatient_browser_from_action() -> SimpleBrowser:
    return SimpleBrowser(
        headless=True,
        config={
            "page": {
                "soft_timeout": 0.5,
                "time_delta": 0.1,
                "new_page_timeout": 0.2,
                "stability_threshold": 0.01,
            }
        },
    )


@pytest.fixture
def runtime_with_browser(browser_from_action: SimpleBrowser) -> Runtime:
    return Runtime(
        starting_variables={"browser": browser_from_action},
        actions=[browser_do_nothing, browser_goto],
    )


def test_browser_no_action(
    runtime_with_browser: Runtime,
) -> None:
    instruction0 = AIToolCall(
        name="browser_do_nothing",
        returned_arguments={"browser": "<<var:browser>>"},
    )
    assert (
        len(runtime_with_browser.variables["browser"].value_repr_history) == 1
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[instruction0],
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
            "url": test_url,
            "return": "browser",
        },
    )
    success, _ = runtime_with_browser.run(
        code_snippets=[],
        tool_calls=[instruction1],
    )

    # And now that we go on the web, the screenshot should be different
    assert success
    assert (
        runtime_with_browser.variables["browser"].value_repr_history[1][1][1]
        != runtime_with_browser.variables["browser"].value_repr_history[2][1][1]
    )


def test_browser_from_action(browser_from_action: SimpleBrowser) -> None:
    assert isinstance(browser_from_action, SimpleBrowser)


def test_browser_from_action_do_nothing(
    browser_from_action: SimpleBrowser,
) -> None:
    _ = browser_do_nothing(browser_from_action, seconds=0.001)


def test_browser_from_action_goto(browser_from_action: SimpleBrowser) -> None:
    _ = browser_goto(browser_from_action, test_url)


def test_browser_from_action_try_actions(
    impatient_browser_from_action: SimpleBrowser,
) -> None:
    logger.debug("The browser has finished initializing")
    for button in ("left", "middle", "right"):
        for click_count in (1, 2, 3):
            browser_click(
                impatient_browser_from_action,
                x=100,
                y=100,
                button=button,
                click_count=click_count,
            )
        browser_mousedown(
            impatient_browser_from_action,
            x=100,
            y=100,
            button=button,
        )
        browser_mouseup(
            impatient_browser_from_action,
            x=100,
            y=100,
            button=button,
        )
    browser_drag(
        impatient_browser_from_action,
        path=[(100, 100), (200, 200), (300, 300)],
        wait_for_load=False,
    )
    browser_mouse_move(
        impatient_browser_from_action,
        x=100,
        y=100,
        wait_for_load=False,
    )
    browser_keypress(
        impatient_browser_from_action,
        keys=["ENTER"],
        wait_for_load=False,
    )
    browser_scroll(
        impatient_browser_from_action,
        direction="down",
        magnitude_px=100,
    )
    browser_scroll_precise(
        impatient_browser_from_action,
        delta_x=100,
        delta_y=100,
    )
    browser_type(
        impatient_browser_from_action,
        text="Hello, World!",
        wait_for_load=False,
    )


def test_browser_from_action_close(browser_from_action: SimpleBrowser) -> None:
    _ = browser_close(browser_from_action)


def test_browser_get_page_title(browser_from_action: SimpleBrowser) -> None:
    browser_goto(browser_from_action, test_url)
    assert browser_get_page_title(browser_from_action) == test_url_title


def test_browser_llm_image_representation(
    browser_from_action_with_url: SimpleBrowser,
) -> None:
    llm_txt_repr, llm_img_repr = browser_from_action_with_url.llm_image_repr()
    assert llm_txt_repr == (
        f"SimpleBrowser(url={test_url}, title='{test_url_title}')"
    )
    assert isinstance(llm_img_repr, str)


########################
# END OF ACTIONS TESTS
########################


@pytest.fixture
def test_url_that_takes_time() -> str:
    url = os.environ.get("TEST_URL_THAT_TAKES_TIME")
    if url is None:  # pragma: no cover
        # Let's not test the tests :)
        msg = "TEST_URL_THAT_TAKES_TIME not set"
        logger.error(msg)
        raise ValueError(msg)
    return url


full_browser = FullBrowser(
    headless=True,
    config=BrowserConfig({"page": {"soft_timeout": 1, "time_delta": 0.1}}),
)
simple_browser = SimpleBrowser(headless=True)


@pytest.fixture
def full_browser_current_page() -> Page:
    return full_browser.current_page


def test_browser_current_page_goto() -> None:
    full_browser.current_page.goto(test_url)


def test_browser_new_page(full_browser_current_page: Page) -> None:
    full_browser.current_context.new_page()
    assert full_browser.current_page is not None
    assert full_browser.current_page != full_browser_current_page


def test_browser_new_page_manual(full_browser_current_page: Page) -> None:
    page = Page(full_browser.instance.contexts[0], full_browser.config)
    assert page.pw_page is not None
    assert page.pw_page != full_browser_current_page.pw_page


def test_browser_new_page_manual_without_instance_crashes() -> None:
    with pytest.raises(
        ValueError, match="Either `bc` or `config` must be provided if called"
    ):
        _ = Page()


# New context
# New page
# Do stuff with step


def test_browser_current_page_goto_directly_with_inputs() -> None:
    full_browser.current_page.goto(test_url_with_inputs)


def test_browser_current_url() -> None:
    assert full_browser.current_page.url == test_url_with_inputs


def test_browser_current_page_title() -> None:
    assert full_browser.current_page.title is not None


def test_browser_new_step_manual() -> None:
    step = Step(
        full_browser.current_page.pw_page, full_browser.config, last_step_n=999
    )
    assert step.artifacts.new_download is None


def test_browser_current_step_no_download() -> None:
    step = full_browser.current_step
    assert step.artifacts.new_download is None


def test_page_draw(full_browser_current_page: Page) -> None:
    page = full_browser_current_page
    draw_boxes(page)


def test_page_undraw(full_browser_current_page: Page) -> None:
    undraw_boxes(full_browser_current_page)


def test_page_draw_with_chaos(full_browser_current_page: Page) -> None:
    page = full_browser_current_page
    with pytest.raises(TimeoutError, match="We couldn't draw the nodes"):
        draw_boxes(page, chaos=True)


def test_browser_scroll(full_browser_current_page: Page) -> None:
    full_browser_current_page.scroll(direction="down")


def test_browser_wait_for_load(full_browser_current_page: Page) -> None:
    full_browser_current_page.wait_for_load()


def test_browser_scroll_with_height(full_browser_current_page: Page) -> None:
    full_browser_current_page.scroll(direction="up", height=10)


def test_browser_bad_scroll(full_browser_current_page: Page) -> None:
    with pytest.raises(ValueError, match="Invalid direction"):
        full_browser_current_page.scroll(direction="sideways")  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]


#################
# TIMEOUT TESTS
#################

impatient_browser = SimpleBrowser(
    headless=True,
    config={
        "page": {
            "soft_timeout": 0.4,
            "time_delta": 0.1,
            "stability_threshold": 0.01,
        }
    },
)
very_impatient_browser = SimpleBrowser(
    headless=True,
    config={
        "page": {
            "hard_timeout": 0.15,
            "time_delta": 0.01,
            "stability_threshold": 0.01,
        }
    },
)


def test_browser_soft_timeout(test_url_that_takes_time: str) -> None:
    _ = impatient_browser.goto(test_url_that_takes_time)


# TODO(lemeb): Get this test to work properly
# CTUS-33
# def test_browser_hard_timeout(test_url_that_takes_time: str) -> None:
#    from playwright._impl._errors import TimeoutError   # noqa: ERA001
#    with pytest.raises(TimeoutError, match="Page.goto: Timeout"):
#         very_impatient_browser.goto(test_url_that_takes_time)  # noqa: ERA001


def test_impatient_browser_close() -> None:
    _ = impatient_browser.close()


def test_very_impatient_browser_close() -> None:
    _ = very_impatient_browser.close()


#######################
# END OF TIMEOUT TESTS
#######################


def test_browser_bad_device() -> None:
    with pytest.raises(KeyError, match="'deficient'"):
        _ = SimpleBrowser(
            headless=True,
            # mypy bug here, hence the comment
            config={"context": {"device_type": "deficient"}},
        )


#######################
# SIMPLE BROWSER TESTS
#######################


def test_simple_browser_goto() -> None:
    _ = simple_browser.goto(test_url)


def test_browser_current_page_name() -> None:
    assert simple_browser.page_title == "Example Domain"


def test_browser_current_page_url() -> None:
    assert simple_browser.page_url == test_url


def test_browser_page_title_matches_current_page() -> None:
    assert (
        simple_browser.b.current_page.last_step.page_title
        == simple_browser.page_title
    )


def test_browser_page_url_matches_current_page() -> None:
    assert (
        simple_browser.b.current_page.last_step.page_url
        == simple_browser.page_url
    )


def test_browser_last_screenshot_matches_current_page() -> None:
    assert (
        simple_browser.b.current_page.last_step.artifacts.screenshot
        == simple_browser.last_screenshot
    )


def test_browser_get_screenshot() -> None:
    screenshot = get_img_screenshot(simple_browser.page.pw_page)
    assert screenshot is not None


def test_browser_goto_with_inputs() -> None:
    _ = simple_browser.goto(test_url_with_inputs)


def test_browser_goto_with_inputs_checked() -> None:
    _ = simple_browser.goto(test_url_with_inputs)
    p = simple_browser.b.current_page.pw_page
    assert p is not None
    run_async(
        p.locator('input[type="checkbox"]').click(),
        loop=cast("asyncio.AbstractEventLoop", p._loop),  # pyright: ignore[reportPrivateUsage]
    )


@pytest.fixture
def test_browser_new_context() -> BrowserContext:
    pw = full_browser.pw
    instance = full_browser.instance
    return BrowserContext(pw, instance, BrowserConfig())


def test_init_circum_measures_twice(
    test_browser_new_context: BrowserContext,
) -> None:
    _ = run_async(
        test_browser_new_context._init_circumvention_measures(),  # pyright: ignore[reportPrivateUsage]
        loop=cast(
            "asyncio.AbstractEventLoop",
            test_browser_new_context.bc._loop,  # pyright: ignore[reportPrivateUsage]
        ),
    )


########
# SAVING TESTS
#######

browser_that_saves = SimpleBrowser(
    headless=True,
    config={
        "step": {
            "save_screenshot": True,
            "save_screenshot_b64": True,
            "save_html": True,
        }
    },
    writer=recurring_writer,
)


def test_browser_save_all() -> None:
    _ = browser_that_saves.goto(test_url)


def test_browser_goto_remove_bounds() -> None:
    os.environ["TEST_CHAOS_REMOVE_BOUNDS"] = "1"
    with pytest.raises(ValueError, match="Root node bounds is None"):
        _ = simple_browser.goto(test_url)
    os.environ["TEST_CHAOS_REMOVE_BOUNDS"] = "0"


def test_page_browser_close(full_browser_current_page: Page) -> None:
    full_browser_current_page.close()


def test_context_browser_close() -> None:
    for context in full_browser.contexts:
        context.close()


def test_browser_close() -> None:
    full_browser.close()


def test_simple_browser_close() -> None:
    _ = simple_browser.close()


########################
# ASYNC TESTS
# Here we test the async pathways of the browser module.
########################


def test_async_browser() -> None:
    new_b = run_async(
        FullBrowser.init_async(headless=True),
        loop=full_browser.pw._loop,  # pyright: ignore[reportPrivateUsage, reportAny]
    )
    assert new_b is not None


def test_playwright_instance_is_shared() -> None:
    pw1 = run_async(get_or_create_playwright_instance())
    pw2 = run_async(get_or_create_playwright_instance())
    assert pw1 is pw2
