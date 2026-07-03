from toolforge import toolforge


def test_assert_true() -> None:
    assert True


def test_main() -> None:
    assert toolforge.main() is True
