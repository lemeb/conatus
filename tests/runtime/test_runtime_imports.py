"""Test the import functionality of the Runtime class."""

from conatus import action
from conatus_core.runtime.runtime import Runtime
from conatus_core.runtime.variable import RuntimeVariable


def test_import_variable() -> None:
    """Test importing a variable into the runtime state."""
    runtime = Runtime()

    # Test importing with a name
    var = runtime.import_variable(42, "my_number")
    assert isinstance(var, RuntimeVariable)
    assert var.name == "my_number"
    assert var.value == 42  # noqa: PLR2004
    assert var.imported is True
    assert runtime.variables["my_number"] == var

    # Test importing without a name (should generate one)
    var2 = runtime.import_variable("hello")
    assert isinstance(var2, RuntimeVariable)
    assert var2.name.startswith("str_")
    assert var2.value == "hello"
    assert var2.imported is True
    assert runtime.variables[var2.name] == var2


@action
def add_numbers(a: int, b: int) -> int:
    """Add two numbers together.

    Args:
        a: The first number.
        b: The second number.

    Returns:
        The sum of the two numbers.
    """
    return a + b


@action
def multiply_numbers(a: int, b: int) -> int:
    """Multiply two numbers together.

    Args:
        a: The first number.
        b: The second number.

    Returns:
        The product of the two numbers.
    """
    return a * b


def test_import_actions() -> None:
    """Test importing actions into the runtime state."""
    runtime = Runtime()

    # Test importing multiple actions
    runtime.import_actions([add_numbers, multiply_numbers])

    # Verify actions are in the actions_dict
    assert "add_numbers" in runtime.actions_dict
    assert "multiply_numbers" in runtime.actions_dict

    # Verify actions are available
    assert "add_numbers" in runtime.action_availability.now
    assert "multiply_numbers" in runtime.action_availability.now

    # Verify actions can be executed
    result = runtime.execute_action("add_numbers", {"a": 2, "b": 3})
    assert result == [5]

    result = runtime.execute_action("multiply_numbers", {"a": 2, "b": 3})
    assert result == [6]


def test_import_actions_with_state() -> None:
    """Test importing actions with runtime state."""
    runtime = Runtime()

    # Import first action
    runtime.import_actions([add_numbers])
    assert "add_numbers" in runtime.actions_dict
    assert "add_numbers" in runtime.action_availability.now

    # Import second action
    runtime.import_actions([multiply_numbers])
    assert "multiply_numbers" in runtime.actions_dict
    assert "multiply_numbers" in runtime.action_availability.now

    # Verify both actions are still available
    assert "add_numbers" in runtime.action_availability.now
    assert "multiply_numbers" in runtime.action_availability.now

    # Verify both actions can be executed
    result = runtime.execute_action("add_numbers", {"a": 2, "b": 3})
    assert result == [5]

    result = runtime.execute_action("multiply_numbers", {"a": 2, "b": 3})
    assert result == [6]
