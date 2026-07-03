from conatus_core import conatus_core


def test_assert_true() -> None:
    assert True


def test_main() -> None:
    assert conatus_core.main() is True
