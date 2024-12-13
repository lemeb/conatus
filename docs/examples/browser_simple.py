"""Simple example of using the Browser class."""

import time

from conatus.utils.browser import Browser

browser = Browser(
    headless=False,
    config={"context": {"initial_viewport": (550, 700)}},  # type: ignore[dict-item]
)
_ = browser.goto("https://news.ycombinator.com")
time.sleep(5)
