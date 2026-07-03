from conatus_common.common_processing import (
    extract_code_blocks,
    generate_import_statement,
)
from conatus_core.runtime.variable import RuntimeVariable


def test_generate_import_statement_basic() -> None:
    """Test basic import statement generation for a non-builtin type."""
    assert generate_import_statement(list) is None


def test_generate_import_statement_basic_without_skip() -> None:
    """Test basic import statement generation for a non-builtin type."""
    assert generate_import_statement(list, skip_if_builtin=False) == (
        "builtins",
        "list",
    )


def test_generate_import_statement_builtin() -> None:
    """Test that builtin types return None by default."""
    assert generate_import_statement(str) is None
    assert generate_import_statement(int) is None
    assert generate_import_statement(dict) is None


def test_generate_import_statement_builtin_not_skipped() -> None:
    """Test that builtin types return statement when skip_if_builtin=False."""
    assert generate_import_statement(str, skip_if_builtin=False) == (
        "builtins",
        "str",
    )
    assert generate_import_statement(int, skip_if_builtin=False) == (
        "builtins",
        "int",
    )


def test_generate_import_statement_custom_type() -> None:
    """Test import statement generation for a custom type."""

    class CustomType:
        pass

    assert generate_import_statement(CustomType) == (
        __name__,
        "test_generate_import_statement_custom_type.<locals>.CustomType",
    )


class Outer:
    class Inner:
        pass


def test_generate_import_statement_nested_type() -> None:
    """Test import statement generation for a nested type."""

    obj: Outer.Inner = Outer.Inner()
    t = type(obj)

    assert generate_import_statement(t) == (__name__, "Outer.Inner")


def test_generate_import_statement_nested_type_within_fn() -> None:
    """Test import statement generation for a nested type."""

    class Outer2:
        class Inner2:
            pass

    obj: Outer2.Inner2 = Outer2.Inner2()
    t = type(obj)

    assert generate_import_statement(t) == (
        __name__,
        "test_generate_import_statement_nested_type_within_fn.<locals>.Outer2.Inner2",
    )


def test_generate_import_stmt_runtime_variable() -> None:
    """Test import statement generation for a nested type."""

    variable = RuntimeVariable("var", 0)
    t = type(variable)
    t_val = type(variable.value)
    import_statement = generate_import_statement(t)
    assert import_statement == (
        "conatus_core.runtime.variable",
        "RuntimeVariable",
    )
    import_statement_val = generate_import_statement(t_val)
    assert import_statement_val is None


def test_extract_code_blocks() -> None:
    markdown_text = """
    ```python
    print("Hello, world!")
    ```
    """
    code_blocks = extract_code_blocks(markdown_text)
    assert code_blocks == [("python", 'print("Hello, world!")')]
