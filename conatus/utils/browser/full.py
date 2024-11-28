"""FullBrowser instance module.

The original implementation of the browser was inspired by [Globot](
https://github.com/Globe-Engineer/globot) and [WebVoyager](
https://github.com/minorjerry/webvoyager). Thanks to them.

## Mapping the Playwright hierarchy to the Conatus browser classes

A `FullBrowser` module is essentially a wrapper around Playwright. To
understand how `FullBrowser` works, it is essential to do a little primer on
the architecture of Playwright, and especially the hierarchy of its
abstractions:

* A **Playwright instance** controls one or multiple browser instances.
  Playwright can launch a Chrome browser, a Webkit browser, and a second
  Chromium browser, if it so wishes. _Important: we don't do that here. We only
  use one browser at a time._

    * The equivalent of the Playwright instance in Conatus is the
    [`FullBrowser`](full.md#conatus.utils.browser.full.FullBrowser) class.

* A **Playwright browser instance** controls one or multiple browser contexts.
  Think of it as having one normal Chrome window, and one incognito Chrome
  window.

    * The Conatus equivalent of a Playwright browser instance is still the
    [`FullBrowser`](full.md#conatus.utils.browser.full.FullBrowser) class.

* A **Playwright browser context** controls one or multiple pages. Think of a
  page as one tab in the browser.

    * The Conatus equivalent of a Playwright browser context is
    [`BrowserContext`](
    context.md#conatus.utils.browser.context.BrowserContext)
    class, which encapsulates the Playwright `BrowserContext`, and adds some
    extra functionality.

* And so a **Playwright page** is the lowest level of abstraction in Playwright.

    * We keep track of each page in the [`Page`](
    page.md#conatus.utils.browser.page.Page) class, which encapsulates the
    Playwright `Page`, and adds some extra functionality.

* We implement one additional class: [`Step`](
  step.md#conatus.utils.browser.step.Step). We think of every time a page
  changes as a step. This class keeps track of static information at every load,
  such as screenshots, the HTML data, etc.

    * A related class is [`StepArtifacts`](
    step_artifact.md#conatus.utils.browser.artifacts.StepArtifacts), which
    keeps track of the various saveable artifacts related to a page.

This might sound like a lot. In fact, most of the time, you will only want to
use the [`SimpleBrowser`](
browser.md#conatus.utils.browser.simple.SimpleBrowser) class, which
provides a simpler interface to the browser (albeit with a few constraints).
"""

import logging
import sys
from typing import ClassVar

from playwright.sync_api import sync_playwright
from playwright.sync_api._generated import Browser as PlaywrightBrowser
from playwright.sync_api._generated import (
    Playwright,
)
from pydantic import BaseModel, ConfigDict

from conatus.io.file import FileWriter
from conatus.utils.browser.config import BrowserConfig
from conatus.utils.browser.context import BrowserContext
from conatus.utils.browser.page import Page
from conatus.utils.browser.step import Step

logger = logging.getLogger("conatus")


if not hasattr(sys.modules[__name__], "__imported_for_testing__"):
    # We only want to start the Playwright instance once, but we may need to
    # import the rest of this module to check its docstrings.
    # See tests/test_doc.py
    PLAYWRIGHT_INSTANCE: Playwright | None = sync_playwright().start()
else:
    PLAYWRIGHT_INSTANCE = None  # pyright: ignore[reportConstantRedefinition]


DEFAULT_HEADLESS = True

# TODO(lemeb): Use async api so that it's compatible with Jupyter.
# CTUS-18


class FullBrowser(BaseModel):
    """FullBrowser instance module.

    Attributes:
        headless: Whether to run the browser in headless mode.
        pw: The Playwright instance.
        instance: The Playwright browser instance.
        config: The configuration of the browser.
        contexts: The browser context.
        pw_provided: Whether the Playwright instance was provided.
        config: The `BrowserConfig` instance that stores the configuration.
    """

    model_config: ClassVar[ConfigDict] = ConfigDict(
        arbitrary_types_allowed=True
    )
    headless: bool = DEFAULT_HEADLESS
    pw: Playwright
    instance: PlaywrightBrowser
    contexts: list[BrowserContext]
    config: BrowserConfig

    def __init__(
        self,
        *,
        headless: bool = DEFAULT_HEADLESS,
        writer: FileWriter | None = None,
        config: BrowserConfig | None = None,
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
                context.md#conatus.utils.browser.context.BrowserContext) and
                [`Page`](page.md#conatus.utils.browser.page.Page) for the
                available options. Defaults to {}.

        Raises:
            ValueError: if no Playwright instance is started before creating a
                `FullBrowser`.
        """
        if PLAYWRIGHT_INSTANCE is None:  # pragma: no cover
            msg = "Please start Playwright before creating a FullBrowser."
            logger.error(msg)
            raise ValueError(msg)
        pw = PLAYWRIGHT_INSTANCE
        instance = pw.chromium.launch(headless=headless)
        config = BrowserConfig() if config is None else config
        # We override the writer if it was provided
        config.writer = writer if (writer is not None) else config.writer
        context = BrowserContext(pw, instance, config)
        data: dict[
            str,
            Playwright
            | PlaywrightBrowser
            | list[BrowserContext]
            | BrowserConfig,
        ] = {}
        data["pw"] = pw
        data["instance"] = instance
        data["contexts"] = [context]
        data["config"] = config
        super().__init__(**data)

    def close(self, *, including_pw: bool = False) -> None:
        """Close the browser.

        Args:
            including_pw: Whether to close the Playwright instance. Defaults to
                False. You should only close the Playwright instance if know
                what you are doing.
        """
        self.instance.close()
        self.pw.stop() if including_pw is True else None

    @property
    def current_context(self) -> BrowserContext:
        """Get the current context.

        We define current context as the last context in the list of contexts.

        Returns:
            BrowserContext: The current context.
        """
        return self.contexts[-1]

    @property
    def current_page(self) -> Page:
        """Get the current page.

        We define current page as the last page in the last context.

        Returns:
            Page: The current page.
        """
        return self.current_context.pages[-1]

    @property
    def current_step(self) -> Step:
        """Get the current step.

        We define it as the last step in the last page in the last context.

        Returns:
            Step: The current step.
        """
        return self.current_page.last_step
