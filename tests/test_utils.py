from conatus.utils.common_processing import generate_import_statement


def test_generate_import_statement_basic() -> None:
    """Test basic import statement generation for a non-builtin type."""
    assert generate_import_statement(list) is None


def test_generate_import_statement_basic_without_skip() -> None:
    """Test basic import statement generation for a non-builtin type."""
    assert (
        generate_import_statement(list, skip_if_builtin=False)
        == "from builtins import list"
    )


def test_generate_import_statement_builtin() -> None:
    """Test that builtin types return None by default."""
    assert generate_import_statement(str) is None
    assert generate_import_statement(int) is None
    assert generate_import_statement(dict) is None


def test_generate_import_statement_builtin_not_skipped() -> None:
    """Test that builtin types return statement when skip_if_builtin=False."""
    assert (
        generate_import_statement(str, skip_if_builtin=False)
        == "from builtins import str"
    )
    assert (
        generate_import_statement(int, skip_if_builtin=False)
        == "from builtins import int"
    )


def test_generate_import_statement_custom_type() -> None:
    """Test import statement generation for a custom type."""

    class CustomType:
        pass

    assert (
        generate_import_statement(CustomType)
        == f"from {__name__} import CustomType"
    )


def test_generate_import_statement_nested_type() -> None:
    """Test import statement generation for a nested type."""

    class Outer:
        class Inner:
            pass

    assert (
        generate_import_statement(Outer.Inner)
        == f"from {__name__} import Inner"
    )
