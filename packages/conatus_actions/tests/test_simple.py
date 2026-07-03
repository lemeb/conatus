from conatus_actions import conatus_actions


def test_assert_true() -> None:
    assert True


def test_main() -> None:
    assert conatus_actions.main() is True
