"""Simple example of using the Browser class."""

import time

from conatus_browser.browser import Browser

browser = Browser(
    headless=False,
    config={"context": {"initial_viewport": (550, 700)}},
)
_ = browser.goto("https://news.ycombinator.com")
time.sleep(5)
