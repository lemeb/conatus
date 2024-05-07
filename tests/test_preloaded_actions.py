"""Testing our preloaded actions."""

from conatus.utils.browser.browser import Browser

headless_browser = Browser(headless=True, soft_timeout=3, time_delta=0.1)

# def test_browser_start() -> None:
#     """Test the StartBrowser action."""
#     StartBrowser().execute_wrapper()           # noqa: ERA001
