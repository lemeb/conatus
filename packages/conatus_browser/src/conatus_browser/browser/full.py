"""FullBrowser instance module.

The original implementation of the browser was inspired by [Globot](
https://github.com/Globe-Engineer/globot) and [WebVoyager](
https://github.com/minorjerry/webvoyager). Thanks to them.


![Browser hierarchy](../../NarrativeSlides/NarrativeSlides.032.jpeg)

## Mapping the Playwright hierarchy to the Conatus browser classes

A [`FullBrowser`][conatus_browser.browser.full.FullBrowser] module is
essentially a wrapper around Playwright. To understand how
[`FullBrowser`][conatus_browser.browser.full.FullBrowser] works, it is
essential to do a little primer on the architecture of Playwright, and
especially the hierarchy of its abstractions:

### Playwright instance
A **Playwright instance** controls one or multiple browser instances.
Playwright can launch a Chrome browser, a Webkit browser, and a second
Chromium browser, if it so wishes.

The equivalent of the Playwright instance in Conatus is the
[`FullBrowser`][conatus_browser.browser.full.FullBrowser] class.

!!! warning
Unlike Playwright, Conatus does not support multiple browser instances.

### Browser instance

A **Playwright browser instance** controls one or multiple browser contexts.
Think of it as having one normal Chrome window, and one incognito Chrome
window.

The Conatus equivalent of a Playwright browser instance is still the
[`FullBrowser`][conatus_browser.browser.full.FullBrowser] class.

### Browser context

A **Playwright browser context** controls one or multiple pages. Think of a
page as one tab in the browser.

The Conatus equivalent of a Playwright browser context is
[`BrowserContext`](
context.md#conatus_browser.browser.context.BrowserContext)
class, which encapsulates the Playwright `BrowserContext`, and adds some
extra functionality.

### Page

A **Playwright page** is the lowest level of abstraction in Playwright.

We keep track of each page in the [`Page`](
page.md#conatus_browser.browser.page.Page) class, which encapsulates the
Playwright `Page`, and adds some extra functionality.

### Step

We implement one additional class: [`Step`](
step.md#conatus_browser.browser.step.Step). We think of every time a page
changes as a step. This class keeps track of static information at every load,
such as screenshots, the HTML data, etc.

A related class is [`StepArtifacts`](
step_artifact.md#conatus_browser.browser.artifacts.StepArtifacts), which
keeps track of the various saveable artifacts related to a page.

## You might not need to use the `FullBrowser` class

This might sound like a lot. In fact, most of the time, you will only want to
use the [`SimpleBrowser`](
browser.md#conatus_browser.browser.simple.SimpleBrowser) class, which
provides a simpler interface to the browser (albeit with a few constraints).
"""
# pyright: reportUninitializedInstanceVariable=false

import asyncio
import logging
import sys
from typing import cast

from conatus_common.io.file import FileWriter
from conatus_common.run_async import run_async
from playwright.async_api import Browser as PlaywrightBrowser
from playwright.async_api import Playwright, async_playwright

from conatus_browser.browser.config import BrowserConfig
from conatus_browser.browser.context import BrowserContext
from conatus_browser.browser.page import Page
from conatus_browser.browser.step import Step

logger = logging.getLogger("conatus")


def _in_ipython() -> bool:  # pragma: no cover
    """Check if we are in an IPython session.

    This is used to trigger the nest_asyncio.apply() call, which is necessary
    because IPython and Playwright do not play well together.

    Returns:
        (bool): True if we are in an IPython session, False otherwise.
    """
    try:
        from IPython.core.getipython import get_ipython

        return get_ipython() is not None  # type: ignore[no-untyped-call]
    except ImportError:
        return False


if not hasattr(sys.modules[__name__], "__imported_for_testing__"):
    # We only want to start the Playwright instance once, but we may need to
    # import the rest of this module to check its docstrings.
    # See tests/test_doc.py
    _playwright_lock: asyncio.Lock | None = asyncio.Lock()
    PLAYWRIGHT_INSTANCE: Playwright | None = None

    if _in_ipython():  # pragma: no cover
        # NOTE: nest_asyncio is not maintained anymore (the maintainer has
        # unfortunately died), so eventually this will have to be replaced with
        # a different solution.
        import nest_asyncio  # pyright: ignore[reportMissingTypeStubs]

        nest_asyncio.apply()  # pyright: ignore[reportUnknownMemberType]
else:
    PLAYWRIGHT_INSTANCE = None  # pyright: ignore[reportConstantRedefinition]
    _playwright_lock = None


async def get_or_create_playwright_instance() -> Playwright:
    """Ensure only one Playwright instance is shared across the session.

    This is necessary because Playwright throws an error if you try to
    create multiple instances.

    Returns:
        (Playwright): The Playwright instance.
    """
    global PLAYWRIGHT_INSTANCE  # noqa: PLW0603

    if PLAYWRIGHT_INSTANCE is None and _playwright_lock is not None:
        async with _playwright_lock:
            # Double-check inside the lock, just to be sure
            if PLAYWRIGHT_INSTANCE is None:  # pragma: no branch
                logger.info("Starting Playwright instance...")
                PLAYWRIGHT_INSTANCE = (  # pyright: ignore[reportConstantRedefinition]
                    await async_playwright().start()
                )

    return cast("Playwright", PLAYWRIGHT_INSTANCE)


DEFAULT_HEADLESS = True

# TODO(lemeb): Use async api so that it's compatible with Jupyter.
# CTUS-18


class FullBrowser:
    """Wrapper around Playwright with full browser capabilities.

    # Init in sync or async context

    You can initialize a `FullBrowser` instance in a synchronous or asynchronous
    contexts:

    ```python
    from conatus_browser.browser.full import FullBrowser

    # Synchronous context
    browser = FullBrowser(headless=True)

    # Async context
    # browser = await FullBrowser.init_async(headless=True)
    ```
    """

    pw: Playwright
    """The Playwright instance.

    Not to be confused with the Playwright browser instance, which is
    `self.instance`. In practice, `pw` will not control multiple browsers;
    we keep the two attributes separate because Playwright has APIs that
    depend on one or the other."""

    instance: PlaywrightBrowser
    """The Playwright browser instance.

    Not to be confused with the Playwright instance, which is `self.pw`."""

    headless: bool
    """Whether to run the browser in headless mode. Defaults to True."""

    contexts: list[BrowserContext]
    """The list of browser contexts."""

    config: BrowserConfig
    """The configuration of the browser."""

    @classmethod
    async def init_async(
        cls,
        *,
        headless: bool = DEFAULT_HEADLESS,
        writer: FileWriter | None = None,
        config: BrowserConfig | None = None,
    ) -> "FullBrowser":
        """Create a FullBrowser instance in an async context.

        Args:
            headless: Whether to run the browser in headless mode. Defaults to
                True.
            writer: The file writer that handles writing logs and outputs.
            config: The `BrowserConfig` instance that stores the configuration.

        Returns:
            (FullBrowser): The FullBrowser instance.
        """
        instance = cls(
            headless=headless, writer=writer, config=config, async_init=True
        )
        await instance._finish_init()
        return instance

    async def _finish_init(
        self,
    ) -> None:
        """Finishes the initialization of the browser."""
        self.instance = await self.pw.chromium.launch(headless=self.headless)
        self.contexts = [
            await BrowserContext.init_async(
                pw=self.pw,
                browser_instance=self.instance,
                config=self.config,
            )
        ]

    def __init__(
        self,
        *,
        headless: bool = DEFAULT_HEADLESS,
        writer: FileWriter | None = None,
        config: BrowserConfig | None = None,
        async_init: bool = False,
    ) -> None:
        # TODO(lemeb): Better way to handle options?
        # CTUS-11
        """Initialize the browser.

        Args:
            headless: Whether to run the browser in headless mode. Defaults to
                True.
            writer: The file writer that handles writing logs and outputs. **If
                you pass a writer, it will override the writer in the config.**
            config: The `BrowserConfig` instance that stores the configuration.
                ```
                {
                    "context": {
                        // Options for new contexts, for ex:
                        "initial_viewport": (width, height),
                    },
                    "page": { // Options for new pages },
                }
                ```
                See  [`BrowserContext`](
                context.md#conatus_browser.browser.context.BrowserContext) and
                [`Page`][conatus_browser.browser.page.Page] for the
                available options. Defaults to {}.
            async_init: Whether to initialize the browser asynchronously.
                The user should not set this parameter. Defaults to False.
        """
        self.headless = headless
        self.pw = (
            run_async(get_or_create_playwright_instance())
            if PLAYWRIGHT_INSTANCE is None
            else PLAYWRIGHT_INSTANCE
        )
        self.config = BrowserConfig() if config is None else config
        # We override the writer if it was provided
        self.config.writer = (
            writer if (writer is not None) else self.config.writer
        )
        if async_init is False:
            run_async(self._finish_init(), loop=self.pw._loop)  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]

    async def close_async(self, *, including_pw: bool = False) -> None:
        """Close the browser in an async context.

        Args:
            including_pw: Whether to close the Playwright instance. Defaults to
                False. You should only close the Playwright instance if know
                what you are doing.
        """
        await self.instance.close()
        await self.pw.stop() if including_pw is True else None

    def close(self, *, including_pw: bool = False) -> None:
        """Close the browser.

        Args:
            including_pw: Whether to close the Playwright instance. Defaults to
                False. You should only close the Playwright instance if know
                what you are doing.
        """
        run_async(
            self.close_async(including_pw=including_pw),
            loop=self.pw._loop,  # noqa: SLF001 # pyright: ignore[reportPrivateUsage, reportAny]
        )

    @property
    def current_context(self) -> BrowserContext:
        """Get the current context.

        We define current context as the last context in the list of contexts.

        Returns:
            (BrowserContext): The current context.
        """
        return self.contexts[-1]

    @property
    def current_page(self) -> Page:
        """Get the current page.

        We define current page as the last page in the last context.

        Returns:
            (Page): The current page.
        """
        return self.current_context.pages[-1]

    @property
    def current_step(self) -> Step:
        """Get the current step.

        We define it as the last step in the last page in the last context.

        Returns:
            (Step): The current step.
        """
        return self.current_page.last_step
