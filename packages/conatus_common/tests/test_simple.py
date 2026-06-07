from conatus_common import conatus_common


def test_assert_true() -> None:
    assert True


def test_main() -> None:
    assert conatus_common.main() is True
