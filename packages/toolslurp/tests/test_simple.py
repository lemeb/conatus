from toolslurp import toolslurp


def test_assert_true() -> None:
    assert True


def test_main() -> None:
    assert toolslurp.main() is True
