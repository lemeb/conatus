"""Validating the input and outputs of actions."""

import pytest

from conatus.actions.action import action
from conatus.actions.exceptions import ActionWrongParamsError
from conatus.actions.utils.type_hint_handling import FunctionType, ParamType
from conatus.utils.logger import logger
from tests.fixtures.raw_functions import simple_func_0


def check_params_of(
    func: FunctionType, *args: ParamType, **kwargs: ParamType
) -> dict[str, ParamType] | None:
    a = action(func)
    res = a._check_params(*args, **kwargs)  # pyright: ignore[reportPrivateUsage]
    _ = func(*args, **kwargs)
    return res


def advanced_params(
    # Positional-only parameters (before /)
    a: int,
    b: int,  # required
    c: int = 1,  # optional with default
    /,
    # Regular positional or keyword parameters with default
    d: int = 4,  # must have default since it comes after /
    e: int = 5,  # must have default
    f: int = 6,  # optional with default
    # Variable positional parameters
    *args: int | str,
    # Keyword-only parameters (after *)
    h: int,
    k: int,  # required
    l_: int = 10,  # optional with default
    # Variable keyword parameters
    **kwargs: int | str,
) -> dict[str, dict[str, int] | tuple[int | str, ...] | dict[str, int | str]]:
    """Demonstrates all Python parameter types with correct ordering.
    After the / separator, parameters must have default values.

    Args:
        a, b: Required positional-only parameters
        c: Optional positional-only parameter (default=1)
        d, e, f: Optional positional-or-keyword parameters with defaults
        *args: Variable positional parameters
        h, k: Required keyword-only parameters
        l: Optional keyword-only parameter (default=10)
        **kwargs: Variable keyword parameters

    Returns:
        A dictionary with the parameters as keys and their values as values.
    """
    logger.debug(f"Positional-only: a={a}, b={b}, c={c}")
    logger.debug(f"Positional-or-keyword: d={d}, e={e}, f={f}")
    logger.debug(f"Variable positional (*args): {args}")
    logger.debug(f"Keyword-only: h={h}, k={k}, l={l_}")
    logger.debug(f"Variable keyword (**kwargs): {kwargs}")

    return {
        "positional_only": {"a": a, "b": b, "c": c},
        "positional_or_keyword": {"d": d, "e": e, "f": f},
        "variable_positional": args,
        "keyword_only": {"h": h, "k": k, "l_": l_},
        "variable_keyword": kwargs,
    }


def test_advanced_params_0() -> None:
    """Test the advanced_params function.

    A quirk of this test is that we override the default value of `c`
    in the keyword-only parameters.
    """
    assert advanced_params(
        1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, h=0, k=1, l_=10, c=2
    ) == {
        "positional_only": {"a": 1, "b": 2, "c": 3},
        "positional_or_keyword": {"d": 4, "e": 5, "f": 6},
        "variable_positional": (7, 8, 9, 10, 11),
        "keyword_only": {"h": 0, "k": 1, "l_": 10},
        "variable_keyword": {"c": 2},
    }


def test_advanced_params_1() -> None:
    """Test the advanced_params function."""
    assert advanced_params(1, 2, c=2, h=0, k=1) == {
        "positional_only": {"a": 1, "b": 2, "c": 1},
        "positional_or_keyword": {"d": 4, "e": 5, "f": 6},
        "variable_positional": (),
        "keyword_only": {"h": 0, "k": 1, "l_": 10},
        "variable_keyword": {"c": 2},
    }


# Simple functions to test the parameter handling


def func_3(a: int, b: int, /, c: int) -> None:
    _ = (a, b, c)


def test_simple_func_0() -> None:
    with pytest.raises(
        ActionWrongParamsError,
        match=(
            r"Too many positional arguments. We expected 0 to 2 positional "
            r"arguments, but we got 3 positional arguments."
        ),
    ):
        _ = check_params_of(simple_func_0, 1, 2, 3)


def test_func_3_a() -> None:
    assert check_params_of(func_3, 1, 2, 3) == {"a": 1, "b": 2, "c": 3}


def test_func_3_b() -> None:
    with pytest.raises(
        ActionWrongParamsError, match="Missing required positional argument: b"
    ):
        _ = check_params_of(func_3, 1)


def test_func_3_c() -> None:
    with pytest.raises(
        ActionWrongParamsError,
        match="Missing required positional argument: b",
    ):
        _ = check_params_of(func_3, 1, c=3)


def test_func_3_d() -> None:
    assert check_params_of(func_3, 1, 2, 3) == {"a": 1, "b": 2, "c": 3}


def test_func_3_e() -> None:
    with pytest.raises(
        ActionWrongParamsError,
        match=r"Missing required positional argument: b \(seems like you",
    ):
        _ = check_params_of(func_3, 1, c=3, b=10)


def func_4(a: int, b: int = 2, /) -> None:
    _ = (a, b)


def test_func_4_a() -> None:
    assert check_params_of(func_4, 1) == {"a": 1}


def test_func_4_b() -> None:
    assert check_params_of(func_4, 1, 20) == {"a": 1, "b": 20}


def func_5(a: int, b: int = 2, /, d: int = 5, *args: int | str) -> None:
    _ = (a, b, d, args)


def test_func_5_a() -> None:
    assert check_params_of(func_5, 1, 20, 4, 5, 6, 7) == {
        "a": 1,
        "b": 20,
        "d": 4,
        "args": (5, 6, 7),
    }


def test_func_5_b() -> None:
    assert check_params_of(func_5, 1, 200) == {"a": 1, "b": 200}


def test_func_5_c() -> None:
    assert check_params_of(func_5, 1, 201, 4, 5, 6, 7) == {
        "a": 1,
        "b": 201,
        "d": 4,
        "args": (5, 6, 7),
    }


def test_func_5_d() -> None:
    assert check_params_of(func_5, 1, 201, 4, 5, 6) == {
        "a": 1,
        "b": 201,
        "d": 4,
        "args": (5, 6),
    }


def test_func_5_e() -> None:
    with pytest.raises(
        ActionWrongParamsError,
        match=(
            r"Too many keyword arguments. We expected 0 keyword arguments,"
            r" but we got 2 keyword arguments"
        ),
    ):
        _ = check_params_of(func_5, 1, 2, 4, 5, 6, 7, d=10, e=1999)


def func_6(a: int, b: int, /, d: int, **kwargs: int | str) -> None:
    _ = (a, b, d, kwargs)


def test_func_6_a() -> None:
    with pytest.raises(
        ActionWrongParamsError,
        match="Missing required positional or keyword argument: d",
    ):
        _ = check_params_of(func_6, 1, 2)


def test_func_6_b() -> None:
    assert check_params_of(func_6, 1, 2, d=10, e=20) == {
        "a": 1,
        "b": 2,
        "d": 10,
        "kwargs": {"e": 20},
    }


def func_7(a: int, b: int, *, d: int, **kwargs: int | str) -> None:
    _ = a, b, d, kwargs


def test_func_7_a() -> None:
    with pytest.raises(
        ActionWrongParamsError,
        match="Missing required keyword-only argument: d",
    ):
        _ = check_params_of(func_7, 1, 2)


def test_func_7_b() -> None:
    assert check_params_of(func_7, 1, 2, d=10, e=20) == {
        "a": 1,
        "b": 2,
        "d": 10,
        "kwargs": {"e": 20},
    }


def func_8(a: int, b: int, /, d: int = 1000) -> None:
    _ = a, b, d


def test_func_8_a() -> None:
    assert check_params_of(func_8, 1, 2, d=10) == {
        "a": 1,
        "b": 2,
        "d": 10,
    }


def test_advanced_params_2() -> None:
    assert check_params_of(
        advanced_params, 20, 40, 60, 2, 3, 4, 5, 6, 7, h=0, k=1
    ) == {
        "a": 20,
        "b": 40,
        "c": 60,
        "d": 2,
        "e": 3,
        "f": 4,
        "args": (5, 6, 7),
        "h": 0,
        "k": 1,
    }


def test_advanced_params_3() -> None:
    assert check_params_of(
        advanced_params,
        20,
        40,
        60,
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        9,
        10,
        11,
        c=2,
        h=0,
        k=1,
    ) == {
        "a": 20,
        "b": 40,
        "c": 60,
        "d": 2,
        "e": 3,
        "f": 4,
        "args": (5, 6, 7, 8, 9, 10, 11),
        "h": 0,
        "k": 1,
        "kwargs": {"c": 2},
    }


def test_advanced_params_4() -> None:
    with pytest.raises(
        ActionWrongParamsError,
        match="Duplicate argument: f",
    ):
        _ = check_params_of(
            advanced_params,
            20,
            40,
            60,
            2,
            3,
            4,
            5,
            6,
            7,
            8,
            c=2,
            f=10,
            h=0,
            k=1,
            l_=0,
            x=100,
            kwargs="ha",
        )


def test_advanced_params_5() -> None:
    assert check_params_of(
        advanced_params,
        20,
        40,
        60,
        2,
        3,
        4,
        5,
        6,
        7,
        8,
        c=2,
        h=0,
        k=1,
        l_=0,
        x=100,
        kwargs="ha",
    ) == {
        "a": 20,
        "b": 40,
        "c": 60,
        "d": 2,
        "e": 3,
        "f": 4,
        "args": (5, 6, 7, 8),
        "h": 0,
        "k": 1,
        "l_": 0,
        "kwargs": {"c": 2, "x": 100, "kwargs": "ha"},
    }
