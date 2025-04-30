"""Testing the raw functions for coverage."""

import datetime
import sys
from functools import partial
from typing import Any

import numpy as np
import pandas as pd
import pytest
from pydantic import ValidationError

from .raw_functions import (
    ActionTest3,
    Configuration,
    CustomGeneric,
    ProcessingResult,
    Product,
    Shape,
    UserProfile,
    UserSettings,
    analyze_numeric_data,  # pyright: ignore[reportUnknownVariableType]
    base_transformer,
    batch_process,
    calculate_score,  # pyright: ignore[reportUnknownVariableType]
    create_pipeline,
    create_product,
    function_with_fake_tuple_return,
    function_with_no_tuple_return,
    function_with_other_tuple_return,
    function_with_tuple_return,
    get_default_config,
    higher_order_function,
    process_coordinates,
    process_user_data,
    simple_func_0,
    simple_func_1,  # pyright: ignore[reportUnknownVariableType]
    simple_untyped_func,  # pyright: ignore[reportUnknownVariableType]
    transform_data,
    transform_data2,  # pyright: ignore[reportUnknownVariableType]
    update_user_settings,
)

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )

if sys.version_info >= (3, 11):
    UTC = datetime.UTC
else:  # pragma: no cover
    UTC = datetime.timezone.utc  # pyright: ignore[reportUnreachable]


def test_custom_generic() -> None:
    val = CustomGeneric(1)
    assert val.value == 1


def test_shape() -> None:
    val = Shape()
    val.draw()
    assert True


def test_simple_untyped_func() -> None:
    """A simple function with no arguments."""
    simple_untyped_func("hola")  # type: ignore[no-untyped-call]
    assert True


def test_function_with_no_tuple_return() -> None:
    assert function_with_no_tuple_return() == 0


def test_function_with_fake_tuple_return() -> None:
    tuple_ = (10, "20")
    assert function_with_fake_tuple_return(tuple_) == tuple_


def test_function_with_tuple_return() -> None:
    assert function_with_tuple_return() == (1, "test")


def test_function_with_other_tuple_return() -> None:
    assert function_with_other_tuple_return() == (1, "test")


def test_simple_func_0() -> None:
    """Test a simple function with no arguments."""
    assert simple_func_0(10, 20) == 10 + 20


def test_simple_func_1() -> None:
    """Test simple_func_1 with the proper arguments."""
    assert simple_func_1("str", "another str", 1, 2, 3, something_else=10) == (
        [
            "str",
            "another str",
            1,
            2,
            3,
        ],
        {"something_else": 10},
    )


def test_calculate_score() -> None:
    """Test calculate_score with the proper arguments."""
    assert calculate_score(10, 2, [15, 23], 99, "discard") == (  # type: ignore[no-untyped-call]
        (10 * 2) + 15 + 23 + 99
    )


def test_process_user_data() -> None:
    """Test process_user_data with the proper arguments."""
    assert process_user_data(
        users={
            "id1": UserProfile(name="John", age=30, is_active=True),
            "id2": UserProfile(name="Jane", age=25, is_active=False),
        },
    ) == [
        ("id1", 30),
    ]


def test_transform_data() -> None:
    """Test transform_data with the proper arguments."""
    df = pd.DataFrame(
        {
            "name": ["John", "Jane"],
            "age": [30, 25],
            "is_active": [True, False],
        }
    )
    target_df = pd.DataFrame(
        {
            "name": ["John", "Jane"],
            "age": [60, 50],
            "is_active": [True, False],
        }
    )

    def transform_func(df: pd.DataFrame) -> pd.DataFrame:
        """Multiply every numeric column by 2.

        Args:
            df (pd.DataFrame): Input DataFrame.

        Returns:
            pd.DataFrame: Transformed DataFrame.
        """
        new_df = df.copy()
        numeric_cols = new_df.select_dtypes(include=["number"]).columns
        new_df[numeric_cols] *= 2
        return new_df

    transformed_df = transform_data(df, transform_func)
    transformed_df_subset = transform_data(
        df, transform_func, ["age", "is_active"]
    )
    assert transformed_df.equals(target_df)  # pyright: ignore[reportUnknownMemberType]
    assert transformed_df_subset.equals(target_df[["age", "is_active"]])  # pyright: ignore[reportUnknownMemberType]


def test_transform_data2() -> None:
    """Test transform_data2 with the proper arguments."""
    df = pd.DataFrame(
        {
            "name": ["John", "Jane"],
            "age": [30, 25],
            "is_active": [True, False],
        }
    )
    target_df = pd.DataFrame(
        {
            "name": ["John", "Jane"],
            "age": [60, 50],
            "is_active": [True, False],
        }
    )

    def transform_func(df: pd.DataFrame) -> pd.DataFrame:
        """Multiply every numeric column by 2.

        Args:
            df (pd.DataFrame): Input DataFrame.

        Returns:
            pd.DataFrame: Transformed DataFrame.
        """
        new_df = df.copy()
        numeric_cols = new_df.select_dtypes(include=["number"]).columns
        new_df[numeric_cols] *= 2
        return new_df

    transformed_df = transform_data2(df, transform_func)  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
    assert transformed_df.equals(target_df)  # pyright: ignore[reportUnknownMemberType]
    transformed_df_subset = transform_data2(
        df,  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
        transform_func,
        ["age", "is_active"],
    )
    assert transformed_df_subset.equals(target_df[["age", "is_active"]])  # pyright: ignore[reportUnknownMemberType]


def test_analyze_numeric_data() -> None:
    """Test analyze_numeric_data with the proper arguments."""
    data = [10, 20, 30, 40, 50]
    threshold = 30
    expected_data_over_threshold = np.array([x for x in data if x > threshold])
    expected_mean = np.mean(data)
    expected_max = np.max(data)  # pyright: ignore[reportAny]
    expected_min = np.min(data)  # pyright: ignore[reportAny]

    result, data_over_threshold = analyze_numeric_data(data, threshold)  # pyright: ignore[reportUnknownVariableType]
    assert result == expected_mean
    assert np.array_equal(data_over_threshold, expected_data_over_threshold)  # pyright: ignore[reportUnknownArgumentType]

    result, data_over_threshold = analyze_numeric_data(data, threshold, "mean")  # pyright: ignore[reportUnknownVariableType]
    assert result == expected_mean
    assert np.array_equal(data_over_threshold, expected_data_over_threshold)  # pyright: ignore[reportUnknownArgumentType]

    result, data_over_threshold = analyze_numeric_data(data, threshold, "max")  # pyright: ignore[reportUnknownVariableType]
    assert result == expected_max
    assert np.array_equal(data_over_threshold, expected_data_over_threshold)  # pyright: ignore[reportUnknownArgumentType]

    result, data_over_threshold = analyze_numeric_data(data, threshold, "min")  # pyright: ignore[reportUnknownVariableType]
    assert result == expected_min
    assert np.array_equal(data_over_threshold, expected_data_over_threshold)  # pyright: ignore[reportUnknownArgumentType]


def test_empty_items_returns_success() -> None:
    """Test that empty input yields a successful ProcessingResult."""
    before = datetime.datetime.now(tz=UTC)
    result = batch_process([], lambda _: True)
    after = datetime.datetime.now(tz=UTC)

    # must be a ProcessingResult
    assert isinstance(result, ProcessingResult)
    # no errors → success True, data empty
    assert result.success is True
    assert result.data == {}
    # timestamp is UTC and within the call window
    assert result.timestamp.tzinfo is UTC
    assert before <= result.timestamp <= after


def test_successful_processing_with_and_without_id() -> None:
    """Test that items with and without 'id' are recorded correctly."""
    items = [{"id": 1}, {}]

    # returns True only when id>0
    def processor(item: dict[str, object]) -> bool:
        return bool(item.get("id"))

    result = batch_process(items, processor)

    assert isinstance(result, ProcessingResult)
    # "1" from id=1 → True; missing id → "unknown" → False
    assert result.data == {"1": True, "unknown": False}
    assert result.success is True


def test_processor_raises_once_and_then_succeeds() -> None:
    """Test that an exception in processor is captured and returned."""
    items = [{"id": "a"}, {"id": "b"}]

    def processor(item: dict[str, str]) -> bool:
        if item["id"] == "a":
            msg = "failed on a"
            raise ValueError(msg)
        return True

    result = batch_process(items, processor)

    # should return list of exceptions, not ProcessingResult
    assert isinstance(result, list)
    assert len(result) == 1
    assert isinstance(result[0], ValueError)
    assert str(result[0]) == "failed on a"


def test_processor_none_counts_as_type_error() -> None:
    """Test that passing None as processor yields TypeError per item."""
    items = [{"id": 1}, {"id": 3}]
    result = batch_process(items, None)

    # both calls fail with TypeError, so two errors returned
    assert isinstance(result, list)
    assert len(result) == len(items)
    assert all(isinstance(err, TypeError) for err in result)


def test_explicit_max_retries_does_not_affect_flow() -> None:
    """Test that supplying max_retries explicitly doesn't break success path."""
    items = [{"id": 42}]
    result = batch_process(items, lambda _: False, max_retries=0)

    # even though processor returns False, that's not an exception
    assert isinstance(result, ProcessingResult)
    assert result.success is True
    assert result.data == {"42": False}


@pytest.fixture
def sample_df() -> pd.DataFrame:
    """A simple DataFrame with one column 'x'.

    Returns:
        pd.DataFrame: DataFrame with one column 'x'.
    """
    return pd.DataFrame({"x": [1, 2, 3]})


def test_pipeline_without_postprocessor(sample_df: pd.DataFrame) -> None:
    """Preprocessor + two transformers, no postprocessor → returns DataFrame."""
    calls: list[str] = []

    def preprocessor(df: pd.DataFrame) -> pd.DataFrame:
        calls.append("pre")
        # multiply x by 2
        return df.assign(x=df["x"] * 2)  # pyright: ignore[reportUnknownMemberType]

    def transformer1(df: pd.DataFrame) -> pd.DataFrame:
        calls.append("t1")
        # add 1 to x
        return df.assign(x=df["x"] + 1)  # pyright: ignore[reportUnknownMemberType]

    def transformer2(df: pd.DataFrame) -> pd.DataFrame:
        calls.append("t2")
        # subtract 3 from x
        return df.assign(x=df["x"] - 3)  # pyright: ignore[reportUnknownMemberType]

    pipeline = create_pipeline(
        preprocessor=preprocessor,
        transformers=[transformer1, transformer2],
        postprocessor=None,
    )

    out = pipeline(sample_df)

    # pipeline should return a DataFrame
    assert isinstance(out, pd.DataFrame)
    expected = ((sample_df["x"] * 2) + 1) - 3  # pyright: ignore[reportUnknownVariableType]
    pd.testing.assert_series_equal(out["x"], expected)  # pyright: ignore[reportUnknownMemberType]

    # ensure each stage was called exactly once, in order
    assert calls == ["pre", "t1", "t2"]


def test_pipeline_with_postprocessor(sample_df: pd.DataFrame) -> None:
    calls: list[str] = []

    def preprocessor(df: pd.DataFrame) -> pd.DataFrame:
        calls.append("pre")
        return df

    def transformer(df: pd.DataFrame) -> pd.DataFrame:
        calls.append("tf")
        # create new column y = x^2
        return df.assign(y=df["x"] ** 2)  # pyright: ignore[reportUnknownMemberType]

    def postprocessor(df: pd.DataFrame) -> dict[str, Any]:  # pyright: ignore[reportExplicitAny]
        calls.append("post")
        # return summary stats
        return {"sum_x": int(df["x"].sum()), "sum_y": int(df["y"].sum())}  # pyright: ignore[reportUnknownMemberType, reportAny]

    pipeline = create_pipeline(
        preprocessor=preprocessor,
        transformers=[transformer],
        postprocessor=postprocessor,
    )

    out = pipeline(sample_df)

    # pipeline should return a dict from postprocessor
    assert isinstance(out, dict)
    # verify sums
    assert out == {
        "sum_x": int(sample_df["x"].sum()),  # pyright: ignore[reportUnknownMemberType, reportAny]
        "sum_y": int((sample_df["x"] ** 2).sum()),  # pyright: ignore[reportUnknownMemberType, reportAny]
    }

    # all three stages were called
    assert calls == ["pre", "tf", "post"]


def test_pipeline_identity_transform(sample_df: pd.DataFrame) -> None:
    """Edge: zero transformers, no postprocessor → just preprocessor effect."""
    calls: list[str] = []

    def preprocessor(df: pd.DataFrame) -> pd.DataFrame:
        calls.append("pre")
        # drop column x to simulate arbitrary change
        _ = df
        return pd.DataFrame({"z": [0, 0, 0]})

    pipeline = create_pipeline(
        preprocessor=preprocessor,
        transformers=[],
        postprocessor=None,
    )

    out = pipeline(sample_df)
    assert isinstance(out, pd.DataFrame)

    # DataFrame should only have 'z'
    assert list(out.columns) == ["z"]
    assert calls == ["pre"]


def test_pipeline_type_signature() -> None:
    def pre(df: pd.DataFrame) -> pd.DataFrame:
        assert isinstance(df, pd.DataFrame)
        return df

    test_df = pd.DataFrame({"x": [1, 2, 3]})
    assert pre(test_df) is test_df

    pipeline = create_pipeline(
        preprocessor=pre, transformers=[], postprocessor=None
    )
    assert callable(pipeline)
    with pytest.raises(AssertionError):
        # should raise AssertionError if input is not a DataFrame
        _ = pipeline("not a dataframe")  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]


def test_base_transformer() -> None:
    """Test the base transformer function."""
    x = 10
    y = 20
    scale = 3.0
    assert base_transformer(x, y, scale) == ((x + y) * scale, x * y * scale)


def test_two_arg_callable_with_empty_extra_args() -> None:
    def add(a: int, b: int) -> float:
        """Return sum as float."""
        return float(a + b)

    result = higher_order_function(func=add, data=(2, 3), extra_args={})
    assert isinstance(result, float)
    assert result == float(2 + 3)


def test_three_arg_callable_with_provided_extra_args() -> None:
    def sum_with_c(a: int, b: int, c: float) -> float:
        """Return a + b + c."""
        return a + b + c

    result = higher_order_function(
        func=sum_with_c,
        data=(1, 2),
        extra_args={"c": 1.5},
    )
    assert result == (1 + 2 + 1.5)


def test_partial_branch_ignores_extra_args() -> None:
    """When func is a functools.partial, extra_args is ignored."""

    def mul(a: int, b: int, factor: float) -> float:
        """Multiply a and b, then by factor.

        Args:
            a (int): First number.
            b (int): Second number.
            factor (float): Factor to multiply by.

        Returns:
            float: Result of multiplication.
        """
        return a * b * factor

    p = partial(mul, factor=10.0)
    result = higher_order_function(
        func=p,
        data=(2, 3),
        extra_args={"factor": 0.1},
    )
    assert result == 2 * 3 * 10.0


@pytest.fixture
def action_test_3() -> ActionTest3:
    """Return a fresh ActionTest3 instance for each test."""
    return ActionTest3(direct_execute=False)


@pytest.mark.parametrize(
    argnames=("records", "expected_avgs"),
    argvalues=[
        ([("a", 10)], [10.0]),
        ([("a", 10), ("b", 20)], [10.0, 15.0]),
        ([("x", 1), ("y", 3), ("z", 6)], [1.0, 2.0, 10 / 3]),
    ],
)
def test_running_average(
    records: list[tuple[str, int]],
    expected_avgs: list[float],
    action_test_3: ActionTest3,
) -> None:
    """Each call appends the record and returns the correct running average."""
    avgs = []
    for rec in records:
        out = action_test_3(record=rec)  # call via ActionTest3(record=…)
        avgs.append(out)  # pyright: ignore[reportUnknownMemberType]
    # match computed averages
    assert avgs == pytest.approx(expected_avgs)  # pyright: ignore[reportUnknownMemberType]
    # logs exactly the records in order
    assert action_test_3.logs == records


class ValidProductData(TypedDict):
    name: str
    price: float
    quantity: int
    sku: str


@pytest.fixture
def valid_data() -> ValidProductData:
    return {
        "name": "Widget",
        "price": 19.99,
        "quantity": 100,
        "sku": "AB123456",
    }


def test_create_product_success_and_type(valid_data: ValidProductData) -> None:
    """Valid data yields a Product instance with matching attributes."""
    prod = create_product(valid_data)
    assert isinstance(prod, Product)
    assert (prod.name, prod.price, prod.quantity, prod.sku) == (
        valid_data["name"],
        valid_data["price"],
        valid_data["quantity"],
        valid_data["sku"],
    )


@pytest.mark.parametrize(
    argnames=("field", "bad_value"),
    argvalues=[
        ("name", ""),  # empty name
        ("price", 0.0),  # non-positive price
        ("quantity", -1),  # negative quantity
        ("sku", "A1234567"),  # pattern mismatch
    ],
)
def test_create_product_validation_errors(
    field: str, bad_value: str | float, valid_data: ValidProductData
) -> None:
    """Invalid field values raise a ValidationError pinpointing that field."""
    data = valid_data.copy()
    data[field] = bad_value  # type: ignore[literal-required]
    with pytest.raises(ValidationError) as exc:
        _ = create_product(data)
    errs = exc.value.errors()
    assert any(err["loc"] == (field,) for err in errs)


def test_get_default_config_creates_expected_configuration() -> None:
    """get_default_config returns Configuration with correct defaults."""
    cfg1 = get_default_config()
    cfg2 = get_default_config()
    # check attribute values
    assert isinstance(cfg1, Configuration)
    assert cfg1.name == "default"
    assert cfg1.version == 1.0
    assert cfg1.enabled is True
    assert cfg1.tags == []
    # tags list is a fresh default each time
    cfg1.tags.append("x")
    assert cfg2.tags == []


@pytest.mark.parametrize(
    argnames=("points", "scale", "expected"),
    argvalues=[
        ((1.0, 2.0, 3.0), (1.0, 1.0, 1.0), (1.0, 2.0, 3.0)),
        ((1.0, 2.0, 3.0), (2.0, 0.5, 10.0), (2.0, 1.0, 30.0)),
    ],
)
def test_process_coordinates_scales_points_correctly(
    points: tuple[float, float, float],
    scale: tuple[float, float, float],
    expected: tuple[float, float, float],
) -> None:
    result = process_coordinates(points=points, scale=scale)
    assert result == expected


def test_update_user_settings_merges_and_overrides() -> None:
    base: UserSettings = {"username": "alice", "email": "a@example.com"}
    # add optional and override required
    age = 30
    updates: dict[str, Any] = {"age": age, "email": "alice@new.com"}  # pyright: ignore[reportExplicitAny]
    out = update_user_settings(current_settings=base, updates=updates)
    # original not mutated
    assert base == {"username": "alice", "email": "a@example.com"}
    # output has merged values
    assert out["username"] == "alice"
    assert out["email"] == "alice@new.com"
    assert out.get("age", None) == age
    # missing optional preferences remains absent
    assert "preferences" not in out
