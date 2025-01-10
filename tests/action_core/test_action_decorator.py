"""Testing the `@action` decorator."""

import logging
from dataclasses import dataclass

import pytest

from conatus.actions.action import (
    Action,
    TypedAction,
    action,
    action_function,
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


def test_action_decorator_as_fn_with_action_fails() -> None:
    """Test the `action` decorator with an `action` function as argument."""

    class MyAction(Action):
        @action_function
        def my_fn(self) -> None: ...  # pragma: no branch

    with pytest.raises(
        TypeError, match="decorator can only be used on functions"
    ):
        _ = action(MyAction)


def test_action_decorator_with_action_fails() -> None:
    """Test the `action` decorator with an `action` class as argument."""

    with pytest.raises(
        TypeError, match="decorator can only be used on functions"
    ):

        @action
        class _(Action):  # noqa: N801
            @Action.function
            def my_fn(self) -> None: ...  # pragma: no branch


def test_action_decorator_as_class_with_parentheses() -> None:
    """Test the `action` decorator as a class with parentheses."""
    with pytest.raises(
        TypeError, match="decorator can only be used on functions"
    ):

        @action()  # type: ignore[call-arg] # pyright: ignore[reportUntypedClassDecorator, reportCallIssue]
        class _(Action):  # noqa: N801
            @Action.function
            def my_fn(self) -> None: ...  # pragma: no branch


def test_action_decorator_as_function_with_parentheses() -> None:
    """Test the `action` decorator as a function with parentheses."""
    empty_action = action()(empty_fn)  # type: ignore[call-arg] # pyright: ignore[reportCallIssue, reportUnknownVariableType]
    assert type(empty_action) is TypedAction  # pyright: ignore[reportUnknownArgumentType]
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


@action()  # type: ignore[call-arg] # pyright: ignore[reportUntypedFunctionDecorator, reportCallIssue]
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

    @classmethod
    def calculate_years_since_as_cls_method(cls, year: int) -> int:
        """Calculate the number of years since the reference year.

        Args:
            year: The year to calculate the difference from

        Returns:
            The number of years since the reference year
        """
        return year - cls.reference_year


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
    years_since = action()(  # type: ignore[call-arg] # pyright: ignore[reportUnknownVariableType, reportCallIssue]
        YearsSince(reference_year=1980).calculate_years_since
    )
    assert type(years_since) is TypedAction  # pyright: ignore[reportUnknownArgumentType]
    exp_res = 2021 - 1980
    assert years_since(2021) == exp_res


def test_action_decorator_on_unbound_instance_method() -> None:
    """Test the `action` decorator on a class method.

    The subtle difference here is that the method is not bound to an instance.
    And it's also not a function within an `Action`!
    """
    years_since = action(YearsSince.calculate_years_since)
    assert type(years_since) is TypedAction
    exp_res = 2021 - 1970
    assert years_since(YearsSince(), 2021) == exp_res


def test_action_decorator_on_class_method() -> None:
    """Test the `action` decorator on a class method."""
    years_since = action(YearsSince.calculate_years_since_as_cls_method)
    assert type(years_since) is TypedAction
    exp_res = 2021 - 1970
    assert years_since(2021) == exp_res


# Let's redefine the class, but now with the decorator inside it
@dataclass
class YSWithActionInside:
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
    years_since = YSWithActionInside().calculate_years_since

    assert type(years_since) is TypedAction

    assert (
        YSWithActionInside.calculate_years_since(YSWithActionInside(), 2021)
        == 2021 - 1970
    )


# Let's redefine the class, but now with as_passthrough
@dataclass
class YSWithActionInsidePassthrough:
    reference_year: int = 1970

    @action(as_passthrough=True)
    def calculate_years_since(self, year: int) -> int:
        """Calculate the number of years since the reference year.

        Args:
            year: The year to calculate the difference from

        Returns:
            The number of years since the reference year
        """
        return year - self.reference_year


def test_action_decorator_inside_class_passthrough() -> None:
    """Test the `action` decorator inside a class."""
    years_since = YSWithActionInsidePassthrough().calculate_years_since
    assert type(years_since) is not TypedAction  # type: ignore[comparison-overlap]

    assert (
        YSWithActionInsidePassthrough(
            reference_year=1990
        ).calculate_years_since(2021)
        == 2021 - 1990
    )
    assert (
        YSWithActionInsidePassthrough().calculate_years_since(2021)
        == 2021 - 1970
    )
    assert (
        YSWithActionInsidePassthrough.calculate_years_since(
            YSWithActionInsidePassthrough(), 2021
        )
        == 2021 - 1970
    )


def test_action_decorator_on_fn_with_args() -> None:
    def fn_with_args() -> None: ...  # pragma: no branch

    action_fn = action(fn_with_args)
    assert type(action_fn) is TypedAction
