"""Testing the `@action` decorator."""

import logging
from dataclasses import dataclass

import pytest

from conatus.actions.actionv3 import (
    TypedAction,
    action,
    typeify,
)
from tests.fixtures.raw_functions import (
    empty_fn,
)

logger = logging.getLogger("conatus")
# Testing the `action` decorator


def test_action_decorator_as_function() -> None:
    """Test the `action` decorator as a function."""
    empty_action = action(empty_fn)
    assert type(empty_action) is TypedAction
    assert empty_action() is None


def test_action_decorator_as_function_with_parentheses() -> None:
    """Test the `action` decorator as a function with parentheses."""
    empty_action = action()(empty_fn)
    assert type(empty_action) is TypedAction
    assert empty_action() is None


def test_action_decorator_as_function_with_kwargs() -> None:
    """Test the `action` decorator as a function with keyword arguments."""
    desc = "This is a test action"
    empty_action = action(empty_fn, desc=desc)
    assert type(empty_action) is TypedAction
    assert empty_action._function_info.description == desc  # pyright: ignore[reportPrivateUsage]
    assert empty_action() is None


@action
def not_so_empty_fn(x: int) -> int:
    return x


def test_bare_action_decorator() -> None:
    """Test the `action` decorator in a bare way."""
    assert type(not_so_empty_fn) is TypedAction
    value = 10
    assert not_so_empty_fn(value) == value


@action()
def even_less_empty_fn(a: int, b: int) -> int:
    return a * 10 + b * 20


def test_bare_action_decorator_with_parentheses() -> None:
    """Test the `action` decorator in a bare way."""
    assert type(even_less_empty_fn) is TypedAction
    a, b = 10, 20
    assert even_less_empty_fn(a, b) == a * 10 + b * 20


@dataclass
class YearsSince:
    reference_year: int = 1970

    def calculate_years_since(self, year: int) -> int:
        """Calculate the number of years since the reference year.

        Args:
            year: The year to calculate the difference from

        Returns:
            The number of years since the reference year
        """
        return year - self.reference_year


def test_typeify_does_not_work_on_random_class() -> None:
    """Test that `typeify` does not work on a random class."""
    with pytest.raises(TypeError):
        _ = typeify(YearsSince.calculate_years_since)  # type: ignore[type-var]  # pyright: ignore[reportArgumentType]


def test_action_decorator_on_method() -> None:
    """Test the `action` decorator on a method."""
    years_since = action(YearsSince(reference_year=1990).calculate_years_since)
    assert type(years_since) is TypedAction
    exp_res = 2021 - 1990
    assert years_since(2021) == exp_res
    # If you want to see what pyright / mypy see there:
    # Normally this should be the right types:
    # if TYPE_CHECKING:
    #     reveal_type(years_since)
    #     reveal_type(years_since(2021))


def test_action_decorator_on_method_with_parentheses() -> None:
    """Test the `action` decorator on a method with parentheses."""
    years_since = action()(
        YearsSince(reference_year=1980).calculate_years_since
    )
    assert type(years_since) is TypedAction
    exp_res = 2021 - 1980
    assert years_since(2021) == exp_res


def test_action_decorator_on_class_method() -> None:
    """Test the `action` decorator on a class method."""
    years_since = action(YearsSince.calculate_years_since)
    assert type(years_since) is TypedAction
    exp_res = 2021 - 1970
    assert years_since(YearsSince(), 2021) == exp_res


# Let's redefine the class, but now with the decorator inside it
@dataclass
class YearsSinceWithActionInside:
    reference_year: int = 1970

    @action
    def calculate_years_since(self, year: int) -> int:
        """Calculate the number of years since the reference year.

        Args:
            year: The year to calculate the difference from

        Returns:
            The number of years since the reference year
        """
        return year - self.reference_year


def test_action_decorator_inside_class() -> None:
    """Test the `action` decorator inside a class."""
    years_since = YearsSinceWithActionInside().calculate_years_since
    assert type(years_since) is TypedAction
    with pytest.raises(TypeError):
        years_since(2021)  # type: ignore[call-arg, arg-type] # pyright: ignore[reportCallIssue]


def test_action_decorator_inside_class_with_parentheses() -> None:
    """Test the `action` decorator inside a class with parentheses."""
    # WARN: The reference_year passed in the line below SHOULD NOT have
    # an effect on the final result. It is intended, albeit not ideal, behavior.
    years_since = YearsSinceWithActionInside(
        reference_year=1960
    ).calculate_years_since
    assert type(years_since) is TypedAction
    exp_res = 2021 - 1970
    assert years_since(YearsSinceWithActionInside(), 2021) == exp_res
