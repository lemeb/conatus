from conatus_browser import conatus_browser


def test_assert_true() -> None:
    assert True


def test_main() -> None:
    assert conatus_browser.main() is True
