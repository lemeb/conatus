"""Configuration class for the FullBrowser and the classes it calls.

🪫 COMPLETE THE DOC HERE

The way this works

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

from pathlib import Path

from pydantic import BaseModel

from conatus.io.file import FileWriter

DEFAULT_SAVE_SCREENSHOT = False
DEFAULT_SAVE_SCREENSHOT_B64 = False
DEFAULT_SAVE_HTML = False


class StepConfig(BaseModel):
    """Default configuration for the `Step` class.

    Attributes:
        save_screenshot: Whether to save a screenshot of the page.
        save_screenshot_b64: Whether to save a base64 encoded screenshot of the
            page.
        save_html: Whether to save the HTML of the page.
    """

    save_screenshot: bool = DEFAULT_SAVE_SCREENSHOT
    save_screenshot_b64: bool = DEFAULT_SAVE_SCREENSHOT_B64
    save_html: bool = DEFAULT_SAVE_HTML


DEFAULT_HARD_TIMEOUT = 20000
DEFAULT_SOFT_TIMEOUT = 10000
DEFAULT_TIME_DELTA = 0.5
DEFAULT_STABILITY_THRESHOLD = 0.99


class PageConfig(BaseModel):
    """Default configuration for the `Page` class.

    Attributes:
        hard_timeout: The hard timeout for the page, as encoded in Playwright.
        soft_timeout: The soft timeout for the page, which is a looser
            constraint that we manage.
        time_delta: The time delta at which we check for page stability.
        stability_threshold: The threshold for page stability. We consider the
            page stable if the DOM hasn't changed for this amount of time.
    """

    hard_timeout: int = DEFAULT_HARD_TIMEOUT
    soft_timeout: int = DEFAULT_SOFT_TIMEOUT
    time_delta: float = DEFAULT_TIME_DELTA
    stability_threshold: float = DEFAULT_STABILITY_THRESHOLD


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


DEFAULT_HEADLESS = True

# Types to make it easy for user to get type-checking on the dicts
# they pass to config

BrowserContextConfigDict = dict[str, tuple[int, int] | int | float | str]
PageConfigDict = dict[str, int | float]
StepConfigDict = dict[str, bool]
FileWriterDict = dict[str, Path | str | None]

BrowserConfigDict = dict[
    str,
    BrowserContextConfigDict
    | PageConfigDict
    | StepConfigDict
    | FileWriterDict
    | bool,
]


class BrowserConfig(BaseModel):
    """Default configuration for the `FullBrowser` class.

    Attributes:
        headless: Whether to run the browser in headless mode.
        context_cfg (BrowserContextConfig): The configuration
            of `BrowserContext`.
        page_cfg (PageConfig): The configuration of `Page`.
        step_cfg (StepConfig): The configuration of `Step`.
        writer (FileWriter): The file writer that handles writing
            logs and outputs.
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
        from conatus.utils.browser.config import BrowserConfig

        browser_config = BrowserConfig({
            "headless": True,
            "context": {
                "initial_viewport": (1100, 700),
                "device_scale_factor": 1.0,
                "device_type": "Desktop Chrome HiDPI"
            },
            "page": {
                "hard_timeout": 20000,
                "soft_timeout": 10000,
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
