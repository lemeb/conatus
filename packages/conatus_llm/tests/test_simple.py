from conatus_llm import conatus_llm


def test_assert_true() -> None:
    assert True


def test_main() -> None:
    assert conatus_llm.main() is True
