"""Configuration class for the FullBrowser and the classes it calls.

The way this works is that we have a class that defines the configuration
for the `FullBrowser` class. We also have a typed dictionary that defines
the configuration for the `FullBrowser` class.

We have this class to simplify the handling of configuration values.
We also use Pydantic, so that the user can pass a dictionary of
configuration values and we can validate them.

```json
{
    "headless": "bool",
    "context": {
        "initial_viewport": "(int, int)",
        "device_scale_factor": "int | float",
        "device_type": "str"
    },
    "page": {
        "hard_timeout": "int",
        "soft_timeout": "int",
        "time_delta": "float",
        "stability_threshold": "float"
    },
    "step": {
        "save_screenshot": "bool",
        "save_screenshot_b64": "bool",
        "save_html": "bool"
    }
}
```

Confused about the terminology used here? Check out the documentation
for the [`FullBrowser`](../browser/full.md) class.
"""

# TODO(lemeb): Redo config so that it is uniform.
# CTUS-22

import sys
from pathlib import Path

from conatus_common.io.file import FileWriter
from pydantic import BaseModel

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )


DEFAULT_DRAW_BOXES = False
DEFAULT_TAKE_SCREENSHOTS = True
DEFAULT_SAVE_SCREENSHOT = False
DEFAULT_SAVE_SCREENSHOT_B64 = False
DEFAULT_SAVE_HTML = False


class StepConfig(BaseModel):
    """Default configuration for the `Step` class.

    Attributes:
        draw_boxes: Whether to draw boxes around the nodes that can be clicked,
            is inputable, or can be interacted with.
        take_screenshots: Whether to take screenshots of the page. Defaults to
            `True`, but you can set it to `False` for performance gains.
        save_screenshot: Whether to save a screenshot of the page. Will not
            take effect if `take_screenshots` is `False`.
        save_screenshot_b64: Whether to save a base64 encoded screenshot of the
            page. Will not take effect if `take_screenshots` is `False`.
        save_html: Whether to save the HTML of the page.
    """

    draw_boxes: bool = DEFAULT_DRAW_BOXES
    take_screenshots: bool = DEFAULT_TAKE_SCREENSHOTS
    save_screenshot: bool = DEFAULT_SAVE_SCREENSHOT
    save_screenshot_b64: bool = DEFAULT_SAVE_SCREENSHOT_B64
    save_html: bool = DEFAULT_SAVE_HTML


class StepConfigTD(TypedDict, total=False):
    """Typed dictionary for the `StepConfig` class.

    Attributes:
        draw_boxes: Whether to draw boxes around the nodes that can be clicked,
            inputable, or can be interacted with.
        take_screenshots: Whether to take screenshots of the page. Defaults to
            `True`, but you can set it to `False` for performance gains.
        save_screenshot: Whether to save a screenshot of the page. Will not
            take effect if `take_screenshots` is `False`.
        save_screenshot_b64: Whether to save a base64 encoded screenshot of the
            page. Will not take effect if `take_screenshots` is `False`.
        save_html: Whether to save the HTML of the page.
    """

    draw_boxes: bool
    take_screenshots: bool
    save_screenshot: bool
    save_screenshot_b64: bool
    save_html: bool


DEFAULT_HARD_TIMEOUT = 20
"""The hard timeout for the page, as encoded in Playwright.

If the page takes longer than this time to load, we throw an error.
Defaults to 20 seconds.
"""
DEFAULT_SOFT_TIMEOUT = 10
"""The soft timeout for the page, which is a looser constraint that we manage.

If the page takes longer than this time to load, we treat it as if it has
finished loading. Defaults to 10 seconds.
"""
DEFAULT_NEW_PAGE_TIMEOUT = 1
"""The timeout for a new page.

This is the time we wait expecting a new page to load. After that time, new
pages that are launched (say, by clicking a link) will not be waited for.
Defaults to 1 second.
"""
DEFAULT_TIME_DELTA = 0.5
"""The time delta at which we check for page stability.

This is basically the interval at which we check if the page is loaded. We
can't do that every millisecond, because we need to run some expensive-ish
DOM operations. Defaults to 0.5 seconds.
"""
DEFAULT_STABILITY_THRESHOLD = 0.99
"""The threshold for page stability.

We consider the page stable if the DOM hasn't changed by this amount of time.
Defaults to 0.99 seconds.
"""


class PageConfig(BaseModel):
    """Default configuration for the `Page` class.

    Attributes:
        hard_timeout: The hard timeout for the page, as encoded in Playwright.
            If the page takes longer than this time to load, we throw an error.
            Encoded in **seconds**.
        soft_timeout: The soft timeout for the page, which is a looser
            constraint that we manage. If the page takes longer than this time
            to load, we treat it as if it has finished loading. Encoded in
            **seconds**.
        new_page_timeout: The timeout for a new page. This is the time we wait
            expecting a new page to load. After that time, new pages that are
            launched (say, by clicking a link) will not be waited for. Encoded
            in **seconds**.
        time_delta: The time delta at which we check for page stability. This
            is basically the interval at which we check if the page is loaded.
            We can't do that every millisecond, because we need to run some
            expensive-ish DOM operations. Encoded in **seconds**.
        stability_threshold: The threshold for page stability. We consider the
            page stable if the DOM hasn't changed for this amount of time.
    """

    hard_timeout: float = DEFAULT_HARD_TIMEOUT
    soft_timeout: float = DEFAULT_SOFT_TIMEOUT
    new_page_timeout: float = DEFAULT_NEW_PAGE_TIMEOUT
    time_delta: float = DEFAULT_TIME_DELTA
    stability_threshold: float = DEFAULT_STABILITY_THRESHOLD


class PageConfigTD(TypedDict, total=False):
    """Typed dictionary for the `PageConfig` class.

    Attributes:
        hard_timeout: The hard timeout for the page, as encoded in Playwright.
            If the page takes longer than this time to load, we throw an error.
            Encoded in **seconds**.
        soft_timeout: The soft timeout for the page, which is a looser
            constraint that we manage. If the page takes longer than this time
            to load, we treat it as if it has finished loading. Encoded in
            **seconds**.
        new_page_timeout: The timeout for a new page. This is the time we wait
            expecting a new page to load. After that time, new pages that are
            launched (say, by clicking a link) will not be waited for. Encoded
            in **seconds**.
        time_delta: The time delta at which we check for page stability. This
            is basically the interval at which we check if the page is loaded.
            We can't do that every millisecond, because we need to run some
            expensive-ish DOM operations. Encoded in **seconds**.
        stability_threshold: The threshold for page stability. We consider the
            page stable if the DOM hasn't changed for this amount of time.
    """

    hard_timeout: float
    soft_timeout: float
    new_page_timeout: float
    time_delta: float
    stability_threshold: float


DEFAULT_VIEWPORT = (1100, 700)
DEFAULT_SCALE_F = 1.0
DEFAULT_DEVICE_TYPE = "Desktop Chrome HiDPI"


class BrowserContextConfig(BaseModel):
    """Default configuration for the [`BrowserContext`](../browser/context.md) class."""  # noqa: E501

    initial_viewport: tuple[int, int] = DEFAULT_VIEWPORT
    """The initial size of the viewport."""

    device_scale_factor: int | float = DEFAULT_SCALE_F
    """The device scale factor."""

    device_type: str = DEFAULT_DEVICE_TYPE
    """The device type."""


class BrowserContextConfigTD(TypedDict, total=False):
    """Typed dictionary for the `BrowserContextConfig` class.

    Attributes:
        initial_viewport: The initial size of the viewport.
        device_scale_factor: The device scale factor.
        device_type: The device type.
    """

    initial_viewport: tuple[int, int]
    device_scale_factor: int | float
    device_type: str


DEFAULT_HEADLESS = True

# Types to make it easy for user to get type-checking on the dicts
# they pass to config


class FileWriterTD(TypedDict, total=False):
    """Typed dictionary for the `FileWriter` class.

    Attributes:
        base_folder: The base folder to log run outputs to.
        run_folder: The folder to write the outputs of a specific run to.
        log_folder: The folder to write logs to.
        out_folder: The folder to write outputs to.
        debug_folder: The folder to write debug information to.
        run_id: The ID of the run. Defaults to a Unix UTC timestamp.
    """

    base_folder: Path | str | None
    run_folder: Path | str | None
    log_folder: Path | str | None
    out_folder: Path | str | None
    debug_folder: Path | str | None
    run_id: str | None


class BrowserConfigDict(TypedDict, total=False):
    """Typed dictionary for the `BrowserConfig` class.

    Attributes:
        headless: Whether to run the browser in headless mode.
        context: The configuration of `BrowserContext`.
        page: The configuration of `Page`.
        step: The configuration of `Step`.
        writer: The file writer that handles writing logs and outputs.
        run_id: The ID of the run. Defaults to a Unix UTC timestamp.
    """

    headless: bool
    context: BrowserContextConfigTD
    page: PageConfigTD
    step: StepConfigTD
    writer: FileWriterTD


class BrowserConfig(BaseModel):
    """Default configuration for the `FullBrowser` class.

    Attributes:
        headless: Whether to run the browser in headless mode.
        context: The configuration of `BrowserContext`.
        page: The configuration of `Page`.
        step: The configuration of `Step`.
        writer: The file writer that handles writing logs and outputs.
    """

    headless: bool = DEFAULT_HEADLESS
    writer: FileWriter = FileWriter()
    context: BrowserContextConfig = BrowserContextConfig()
    page: PageConfig = PageConfig()
    step: StepConfig = StepConfig()

    def __init__(
        self,
        data_as_dict: BrowserConfigDict | None = None,
    ) -> None:
        """Initialize the configuration.

        Although you could use this class directly, it is intended to be used
        with a dictionary of configuration values.

        ```python
        from conatus_browser.browser.config import BrowserConfig

        browser_config = BrowserConfig({
            "headless": True,
            "context": {
                "initial_viewport": (1100, 700),
                "device_scale_factor": 1.0,
                "device_type": "Desktop Chrome HiDPI"
            },
            "page": {
                "hard_timeout": 20,
                "soft_timeout": 10,
                "time_delta": 0.5,
                "stability_threshold": 0.99
            },
            "step": {
                "save_screenshot": False,
                "save_screenshot_b64": False,
                "save_html": False
            }
        })

        # You can access the values like this
        assert browser_config.headless
        ```

        Args:
            data_as_dict (dict, optional): The configuration as a dictionary.
                Defaults to None.
        """
        if data_as_dict is None:
            data_as_dict = {}
        super().__init__(**data_as_dict)
