"""Functions with various annotations for testing."""

# pyright: reportUnknownParameterType=false, reportUnknownVariableType=false, reportGeneralTypeIssues=false, reportUnknownArgumentType=false
# pyright: reportUnusedParameter=false, reportUnannotatedClassAttribute=false
import copy
import datetime
import sys
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import Enum, auto
from functools import partial
from typing import (
    Annotated,
    Any,
    ClassVar,
    Final,
    ForwardRef,
    Generic,
    Literal,
    Optional,
    Protocol,
    TypeAlias,
    TypeVar,
    Union,  # pyright: ignore[reportDeprecated]
    runtime_checkable,
)

import numpy as np
import pandas as pd
from pandas import DataFrame
from pydantic import BaseModel, Field, PositiveInt, SkipValidation, constr

from conatus._types import ParamType
from conatus.actions.action import Action
from conatus.actions.utils.function_info_types import (
    FunctionInfo,
    FunctionInfoFromDocstring,
    FunctionInfoFromSignature,
    ParamInfo,
    ParamInfoFromDocstring,
    ParamInfoFromSignature,
    ParamKind,
    ReturnInfo,
    ReturnInfoFromDocstring,
    ReturnInfoFromSignature,
)

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )

if sys.version_info >= (3, 11):
    from typing import NotRequired, Required, TypeVarTuple, Unpack

    UTC = datetime.UTC
else:  # pyright: ignore[reportUnreachable] # pragma: no cover
    from typing_extensions import (
        NotRequired,
        Required,
        TypeVarTuple,
        Unpack,
    )

    UTC = datetime.timezone.utc

# Custom types for testing
T = TypeVar("T")


class CustomGeneric(Generic[T]):
    def __init__(self, value: T) -> None:
        self.value = value


class UserProfile(TypedDict):
    name: str
    age: int
    is_active: bool


# Cell 2: Base classes and types
@runtime_checkable
class Drawable(Protocol):
    def draw(self) -> None: ...  # pragma: no branch


class Shape:
    def draw(self) -> None:
        pass


class Tree:
    value: Any
    children: list["Tree"]


class Status(Enum):
    PENDING = auto()
    ACTIVE = auto()
    FAILED = auto()


@dataclass
class Metadata:
    created_at: datetime.datetime
    tags: list[str] = field(default_factory=list)


@dataclass
class Record:
    id: int
    status: Status = Status.PENDING
    metadata: Metadata = field(
        default_factory=lambda: Metadata(datetime.datetime.now(tz=UTC))
    )
    _private: str = field(init=False, default="hidden")


# Cell 3: Type aliases and complex types
# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53

ComplexType: TypeAlias = dict[str, list[int | str]]
Position: TypeAlias = tuple[Annotated[float, "x"], Annotated[float, "y"]]
Ts = TypeVarTuple("Ts")


def empty_fn() -> None:
    """empty"""
    return None  # noqa: RET501


validation_empty_fn = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(),
        returns=ReturnInfoFromSignature(
            raw_type_hint=None,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="empty",
        parameters=OrderedDict(),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="empty_fn",
        description="empty",
        parameters=OrderedDict(),
        returns=ReturnInfo(
            type_hint=None,
            type_hint_for_llm="None",
            description=None,
        ),
    ),
)


def simple_func_0(a: int, b: int) -> int:
    return a + b


validation_simple_func_0 = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            a=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=int,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
            b=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=int,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=int,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description=None, parameters=OrderedDict(), returns=[]
    ),
    function_info=FunctionInfo(
        fn_name="simple_func_0",
        description=None,
        parameters=OrderedDict(
            a=ParamInfo(
                type_hint=int,
                type_hint_for_llm="int",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
            b=ParamInfo(
                type_hint=int,
                type_hint_for_llm="int",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
        ),
        returns=ReturnInfo(
            type_hint=int,
            type_hint_for_llm="int",
            description=None,
        ),
    ),
)


def simple_func_1(  # type: ignore[no-untyped-def]
    required_pos,  # noqa:ANN001
    /,
    pos_or_kw: Annotated[str, "A string to process."],
    *numbers,  # noqa:ANN002
    kw_only: int = 42,  # noqa:ARG001
    **extra,  # noqa:ANN003
) -> tuple[list, dict]:  # type: ignore[type-arg]
    """Processes input data and returns processed results.

    Args:
        required_pos: Required input value (should be float but isn't typed)
        pos_or_kw (str): A string to process
        numbers (list): A list of numbers to process
        kw_only (bool): A keyword-only parameter
        extra (dict): Extra keyword arguments

    Returns:
        list: Combined list of all positional inputs
        keywords (dict): Processed keyword arguments
    """
    all_pos = [required_pos, pos_or_kw] + list(numbers)  # noqa: RUF005
    return all_pos, extra


validation_simple_func_1 = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            required_pos=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_ONLY,
                raw_type_hint=Any,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            pos_or_kw=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Annotated[str, "A string to process."],
                description="A string to process.",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=str,
            ),
            numbers=ParamInfoFromSignature(
                kind=ParamKind.VAR_POSITIONAL,
                raw_type_hint=Any,
                description=None,
                default_value=...,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            kw_only=ParamInfoFromSignature(
                kind=ParamKind.KEYWORD_ONLY,
                raw_type_hint=int,
                description=None,
                default_value=42,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
            extra=ParamInfoFromSignature(
                kind=ParamKind.VAR_KEYWORD,
                raw_type_hint=Any,
                description=None,
                default_value=...,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=tuple[list, dict],  # type: ignore[type-arg]
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Processes input data and returns processed results.",
        parameters=OrderedDict(
            required_pos=ParamInfoFromDocstring(
                raw_type_hint=Any,
                description=(
                    "Required input value (should be float but isn't typed)"
                ),
                default_value=...,
            ),
            pos_or_kw=ParamInfoFromDocstring(
                raw_type_hint="str",
                description="A string to process",
                default_value=...,
            ),
            numbers=ParamInfoFromDocstring(
                raw_type_hint="list",
                description="A list of numbers to process",
                default_value=...,
            ),
            kw_only=ParamInfoFromDocstring(
                raw_type_hint="bool",
                description="A keyword-only parameter",
                default_value=42,
            ),
            extra=ParamInfoFromDocstring(
                raw_type_hint="dict",
                description="Extra keyword arguments",
                default_value=...,
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="list",
                raw_type_hint=None,
                description="Combined list of all positional inputs",
            ),
            ReturnInfoFromDocstring(
                name="keywords",
                raw_type_hint="dict",
                description="Processed keyword arguments",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="simple_func_1",
        description="Processes input data and returns processed results.",
        parameters=OrderedDict(
            required_pos=ParamInfo(
                type_hint=Any,
                type_hint_for_llm="Any",
                kind=ParamKind.POSITIONAL_ONLY,
                description=(
                    "Required input value (should be float but isn't typed)"
                ),
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            pos_or_kw=ParamInfo(
                type_hint=Annotated[str, "A string to process."],
                type_hint_for_llm="str",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="A string to process.",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=str,
            ),
            numbers=ParamInfo(
                type_hint=Any,
                type_hint_for_llm="Any",
                kind=ParamKind.VAR_POSITIONAL,
                description="A list of numbers to process",
                default_value=...,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            kw_only=ParamInfo(
                type_hint=int,
                type_hint_for_llm="int",
                kind=ParamKind.KEYWORD_ONLY,
                description="A keyword-only parameter",
                default_value=42,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
            extra=ParamInfo(
                type_hint=Any,
                type_hint_for_llm="Any",
                kind=ParamKind.VAR_KEYWORD,
                description="Extra keyword arguments",
                default_value=...,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
        ),
        returns=[
            ReturnInfo(
                type_hint=list,
                type_hint_for_llm="list",
                description="list: Combined list of all positional inputs",
            ),
            ReturnInfo(
                type_hint=dict,
                type_hint_for_llm="dict",
                description="keywords: Processed keyword arguments",
            ),
        ],
    ),
)


# Function 1: No type hints, multiple args
def calculate_score(base_score, multiplier, bonus_points, *args, **kwargs):  # type: ignore[no-untyped-def] # noqa: ANN001, ANN002, ANN003, ARG001, ANN201
    final_score = base_score * multiplier + sum(bonus_points)
    for arg in args:
        if isinstance(arg, int | float):
            final_score += arg
    return final_score


validation_calculate_score = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            base_score=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Any,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            multiplier=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Any,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            bonus_points=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Any,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            args=ParamInfoFromSignature(
                kind=ParamKind.VAR_POSITIONAL,
                raw_type_hint=Any,
                description=None,
                default_value=...,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            kwargs=ParamInfoFromSignature(
                kind=ParamKind.VAR_KEYWORD,
                raw_type_hint=Any,
                description=None,
                default_value=...,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=Any,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description=None,
        parameters=OrderedDict(),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="calculate_score",
        description=None,
        parameters=OrderedDict(
            base_score=ParamInfo(
                type_hint=Any,
                type_hint_for_llm="Any",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            multiplier=ParamInfo(
                type_hint=Any,
                type_hint_for_llm="Any",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            bonus_points=ParamInfo(
                type_hint=Any,
                type_hint_for_llm="Any",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            args=ParamInfo(
                type_hint=Any,
                type_hint_for_llm="Any",
                kind=ParamKind.VAR_POSITIONAL,
                description=None,
                default_value=...,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            kwargs=ParamInfo(
                type_hint=Any,
                type_hint_for_llm="Any",
                kind=ParamKind.VAR_KEYWORD,
                description=None,
                default_value=...,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
        ),
        returns=ReturnInfo(
            type_hint=Any,
            type_hint_for_llm="Any",
            description=None,
        ),
    ),
)


# Function 2: Complex nested types
def process_user_data(
    users: dict[str, UserProfile],
    settings: dict[str, str | int | bool] | None = None,  # noqa: ARG001
    flags: set[Literal["active", "pending", "archived"]] = set(),  # noqa: ARG001, B006
) -> list[tuple[str, int]]:
    results = []
    for user_id, profile in users.items():
        if profile["is_active"]:
            results.append((user_id, profile["age"]))
    return results


validation_process_user_data = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            users=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=dict[str, UserProfile],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=dict[str, UserProfile],
            ),
            settings=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=dict[str, str | int | bool] | None,
                description=None,
                default_value=None,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Optional[dict[str, str | int | bool]],
            ),
            flags=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=set[Literal["active", "pending", "archived"]],
                description=None,
                default_value=set(),
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=set[
                    Literal["active", "pending", "archived"]
                ],
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=list[tuple[str, int]],
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description=None,
        parameters=OrderedDict(),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="process_user_data",
        description=None,
        parameters=OrderedDict(
            users=ParamInfo(
                type_hint=dict[str, UserProfile],
                type_hint_for_llm=(
                    "dict[str, tests.fixtures.raw_functions.UserProfile]"
                ),
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=dict[str, UserProfile],
            ),
            settings=ParamInfo(
                type_hint=dict[str, str | int | bool] | None,
                type_hint_for_llm="dict[str, str | int | bool] | None",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=None,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Optional[dict[str, str | int | bool]],
            ),
            flags=ParamInfo(
                type_hint=set[Literal["active", "pending", "archived"]],
                type_hint_for_llm=(
                    "set[Literal['active', 'pending', 'archived']]"
                ),
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=set(),
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=set[
                    Literal["active", "pending", "archived"]
                ],
            ),
        ),
        returns=ReturnInfo(
            type_hint=list[tuple[str, int]],
            type_hint_for_llm="list[tuple[str, int]]",
            description=None,
        ),
    ),
)


# Function 3:
def transform_data(
    data: DataFrame,  # pyright: ignore[reportInvalidTypeForm]
    transformer: Callable[[Any], Any],
    columns: list[str] | None = None,
) -> pd.DataFrame:
    df = data
    if columns:
        return transformer(df[columns])  # type: ignore[no-any-return]
    return transformer(df)  # type: ignore[no-any-return]


validation_transform_data = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            data=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=DataFrame,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            transformer=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Callable[[Any], Any],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            columns=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=list[str] | None,
                description=None,
                default_value=None,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Optional[list[str]],
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=pd.DataFrame,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description=None,
        parameters=OrderedDict(),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="transform_data",
        description=None,
        parameters=OrderedDict(
            data=ParamInfo(
                type_hint=DataFrame,
                type_hint_for_llm="pandas.DataFrame",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            transformer=ParamInfo(
                type_hint=Callable[[Any], Any],
                type_hint_for_llm="Callable[[Any], Any]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            columns=ParamInfo(
                type_hint=list[str] | None,
                type_hint_for_llm="list[str] | None",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=None,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Optional[list[str]],
            ),
        ),
        returns=ReturnInfo(
            type_hint=pd.DataFrame,
            type_hint_for_llm="pandas.DataFrame",
            description=None,
        ),
    ),
)


# Function3b: With custom generics
def transform_data2(
    data: CustomGeneric[ForwardRef("DataFrame")],  # type: ignore[valid-type] # pyright: ignore[reportInvalidTypeForm]
    transformer: Callable[[Any], Any],
    columns: list[str] | None = None,
) -> "pd.DataFrame":
    df = data
    if columns:
        return transformer(df[columns])  # type: ignore[index, no-any-return]
    return transformer(df)  # type: ignore[no-any-return]


validation_transform_data2 = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            data=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=CustomGeneric[ForwardRef("DataFrame")],  # type: ignore[misc]
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            transformer=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Callable[[Any], Any],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            columns=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=list[str] | None,
                description=None,
                default_value=None,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=list[str] | None,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint="pd.DataFrame",
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description=None,
        parameters=OrderedDict(),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="transform_data2",
        description=None,
        parameters=OrderedDict(
            data=ParamInfo(
                type_hint=CustomGeneric[ForwardRef("DataFrame")],  # type: ignore[misc]
                type_hint_for_llm="CustomGeneric[ForwardRef('DataFrame')]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            transformer=ParamInfo(
                type_hint=Callable[[Any], Any],
                type_hint_for_llm="Callable[[Any], Any]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            columns=ParamInfo(
                type_hint=list[str] | None,
                type_hint_for_llm="list[str] | None",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=None,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=list[str] | None,
            ),
        ),
        returns=ReturnInfo(
            type_hint="pd.DataFrame",
            type_hint_for_llm="'pd.DataFrame'",
            description=None,
        ),
    ),
)


# Function 4: Type variables and unions with numpy
def analyze_numeric_data(
    data: list[T] | np.ndarray,  # type: ignore[type-arg]
    threshold: T,
    operation: Literal["mean", "max", "min"] = "mean",
) -> tuple[T, np.ndarray]:  # type: ignore[type-arg]
    """Analyze numeric data based on a threshold and operation.

    Args:
        data (list[T]): The input data to analyze.
        threshold: The threshold value for filtering.
        operation: The operation to perform on the data.

    Returns:
        result (T): The result of the operation.
        data (np.ndarray): The filtered data based on the threshold.
    """
    arr = np.array(data)
    if operation == "mean":
        result = np.mean(arr)
    elif operation == "max":
        result = np.max(arr)
    else:
        result = np.min(arr)
    return result, arr[arr > threshold]


validation_analyze_numeric_data = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            data=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=list[T] | np.ndarray,  # type: ignore[valid-type] # pyright: ignore[reportGeneralTypeIssues]
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            threshold=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=T,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            operation=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Literal["mean", "max", "min"],
                description=None,
                default_value="mean",
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Literal["mean", "max", "min"],
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=tuple[T, np.ndarray],  # type: ignore[type-arg, valid-type]
            # pyright: ignore[reportGeneralTypeIssues]
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Analyze numeric data based on a threshold and operation.",
        parameters=OrderedDict(
            data=ParamInfoFromDocstring(
                raw_type_hint="list[T]",
                description="The input data to analyze.",
                default_value=...,
            ),
            threshold=ParamInfoFromDocstring(
                raw_type_hint=T,
                description="The threshold value for filtering.",
                default_value=...,
            ),
            operation=ParamInfoFromDocstring(
                raw_type_hint=Literal["mean", "max", "min"],
                description="The operation to perform on the data.",
                default_value="mean",
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="result",
                raw_type_hint="T",
                description="The result of the operation.",
            ),
            ReturnInfoFromDocstring(
                name="data",
                raw_type_hint="np.ndarray",
                description="The filtered data based on the threshold.",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="analyze_numeric_data",
        description="Analyze numeric data based on a threshold and operation.",
        parameters=OrderedDict(
            data=ParamInfo(
                type_hint=list[T] | np.ndarray,  # type: ignore[valid-type]
                type_hint_for_llm="list[~T] | numpy.ndarray",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="The input data to analyze.",
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            threshold=ParamInfo(
                type_hint=T,
                type_hint_for_llm="~T",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="The threshold value for filtering.",
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            operation=ParamInfo(
                type_hint=Literal["mean", "max", "min"],
                type_hint_for_llm="Literal['mean', 'max', 'min']",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="The operation to perform on the data.",
                default_value="mean",
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=Literal["mean", "max", "min"],
            ),
        ),
        returns=[
            ReturnInfo(
                type_hint=T,
                type_hint_for_llm="~T",
                description="result: The result of the operation.",
            ),
            ReturnInfo(
                type_hint=np.ndarray,
                type_hint_for_llm="numpy.ndarray",
                description="data: The filtered data based on the threshold.",
            ),
        ],
    ),
)


# Function 5: Dataclass integration and complex return type
@dataclass
class ProcessingResult:
    timestamp: datetime.datetime
    success: bool
    data: dict[str, Any]


def batch_process(
    items: list[dict[str, Any]],
    processor: Callable[[dict[str, Any]], bool] | None,
    max_retries: int = 3 + 2,  # noqa: ARG001
) -> ProcessingResult | list[Exception]:
    errors = []
    processed_data = {}

    for item in items:
        try:
            success = processor(item)  # type: ignore[misc]
            processed_data[str(item.get("id", "unknown"))] = success
        except Exception as e:  # noqa: BLE001, PERF203
            errors.append(e)

    if errors:
        return errors

    return ProcessingResult(
        timestamp=datetime.datetime.now(tz=UTC),
        success=len(errors) == 0,
        data=processed_data,
    )


validation_batch_process = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            items=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=list[dict[str, Any]],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=list[dict[str, Any]],
            ),
            processor=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Callable[[dict[str, Any]], bool] | None,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=None,
            ),
            max_retries=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=int,
                description=None,
                default_value=5,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=ProcessingResult | list[Exception],
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description=None,
        parameters=OrderedDict(),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="batch_process",
        description=None,
        parameters=OrderedDict(
            items=ParamInfo(
                type_hint=list[dict[str, Any]],
                type_hint_for_llm="list[dict[str, Any]]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=list[dict[str, Any]],
            ),
            processor=ParamInfo(
                type_hint=Callable[[dict[str, Any]], bool] | None,
                type_hint_for_llm="Callable[[dict[str, Any]], bool] | None",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=None,
            ),
            max_retries=ParamInfo(
                type_hint=int,
                type_hint_for_llm="int",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=5,  # 3 + 2 evaluated
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
        ),
        returns=ReturnInfo(
            type_hint=ProcessingResult | list[Exception],
            type_hint_for_llm=(
                "tests.fixtures.raw_functions.ProcessingResult"
                " | list[Exception]"
            ),
            description=None,
        ),
    ),
)


# Function 6: Multiple forward refs and nested callables
def create_pipeline(
    preprocessor: Callable[["pd.DataFrame"], "pd.DataFrame"],
    transformers: list[Callable[["pd.DataFrame"], "pd.DataFrame"]],
    postprocessor: Callable[["pd.DataFrame"], dict[str, Any]] | None = None,
) -> Callable[["pd.DataFrame"], Union["pd.DataFrame", dict[str, Any]]]:
    def pipeline(data: "pd.DataFrame") -> Union["pd.DataFrame", dict[str, Any]]:
        result = preprocessor(data)
        for transformer in transformers:
            result = transformer(result)
        if postprocessor:
            return postprocessor(result)
        return result

    return pipeline


validation_create_pipeline = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            preprocessor=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Callable[["pd.DataFrame"], "pd.DataFrame"],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            transformers=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=list[Callable[["pd.DataFrame"], "pd.DataFrame"]],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            postprocessor=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Callable[["pd.DataFrame"], dict[str, Any]] | None,
                description=None,
                default_value=None,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=None,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=Callable[
                ["pd.DataFrame"],
                Union["pd.DataFrame", dict[str, Any]],
            ],
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description=None,
        parameters=OrderedDict(),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="create_pipeline",
        description=None,
        parameters=OrderedDict(
            preprocessor=ParamInfo(
                type_hint=Callable[["pd.DataFrame"], "pd.DataFrame"],
                type_hint_for_llm="Callable[['pd.DataFrame'], 'pd.DataFrame']",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            transformers=ParamInfo(
                type_hint=list[Callable[["pd.DataFrame"], "pd.DataFrame"]],
                type_hint_for_llm=(
                    "list[Callable[['pd.DataFrame'], 'pd.DataFrame']]"
                ),
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            postprocessor=ParamInfo(
                type_hint=Callable[["pd.DataFrame"], dict[str, Any]] | None,
                type_hint_for_llm=(
                    "Callable[['pd.DataFrame'], dict[str, Any]] | None"
                ),
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=None,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=None,
            ),
        ),
        returns=ReturnInfo(
            type_hint=Callable[
                ["pd.DataFrame"], Union["pd.DataFrame", dict[str, Any]]
            ],
            type_hint_for_llm=(
                "Callable[['pd.DataFrame'], "
                "ForwardRef('pd.DataFrame') | dict[str, Any]]"
            ),
            description=None,
        ),
    ),
)


# NOTE: Check `test_action_processing`: For this test, we do the processing
# with `override_type_hint_for_llm = True`.`
def complex_annotations(
    user_id: Annotated[int, "User ID", PositiveInt],
    name: Annotated[str, constr(min_length=2, max_length=50)],
    scores: ComplexType,
    position: Position = (0.0, 0.0),
) -> None:
    """Process user data with complex type annotations.

    Args:
        user_id (int > 0): Positive integer identifying the user
        name: User's name between 2-50 characters
        scores: Complex scoring data structure
        position: Tuple representing x,y coordinates
    """


# NOTE: This test uses `TypeAlias`es (with `ComplexType` and `Position`).
# It would also be nice to have another test leveraging the `type` keyword,
# but because it's new syntax, it's not something that we can even run on
# Python 3.10 - 3.11 even with the sys.version_info check.


validation_complex_annotations = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            user_id=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Annotated[int, "User ID", PositiveInt],
                description="User ID",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
            name=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Annotated[
                    str, constr(min_length=2, max_length=50)
                ],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=str,
            ),
            scores=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=dict[str, list[int | str]],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=dict[str, list[int | str]],
            ),
            position=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=tuple[
                    Annotated[float, "x"], Annotated[float, "y"]
                ],
                description=None,
                default_value=(0.0, 0.0),
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=tuple[
                    Annotated[float, "x"], Annotated[float, "y"]
                ],
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=None,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Process user data with complex type annotations.",
        parameters=OrderedDict(
            user_id=ParamInfoFromDocstring(
                raw_type_hint="int > 0",
                description="Positive integer identifying the user",
                default_value=...,
            ),
            name=ParamInfoFromDocstring(
                raw_type_hint=Annotated[
                    str, constr(min_length=2, max_length=50)
                ],
                description="User's name between 2-50 characters",
                default_value=...,
            ),
            scores=ParamInfoFromDocstring(
                raw_type_hint=dict[str, list[int | str]],
                description="Complex scoring data structure",
                default_value=...,
            ),
            position=ParamInfoFromDocstring(
                raw_type_hint=tuple[
                    Annotated[float, "x"], Annotated[float, "y"]
                ],
                description="Tuple representing x,y coordinates",
                default_value=(0.0, 0.0),
            ),
        ),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="complex_annotations",
        description="Process user data with complex type annotations.",
        parameters=OrderedDict(
            user_id=ParamInfo(
                type_hint=Annotated[int, "User ID", PositiveInt],
                type_hint_for_llm="'int > 0'",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="User ID",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
            name=ParamInfo(
                type_hint=Annotated[str, constr(min_length=2, max_length=50)],
                type_hint_for_llm=(
                    "Annotated[str, Annotated[str, "
                    "StringConstraints(strip_whitespace=None,"
                    " to_upper=None, to_lower=None, strict=None, min_length=2,"
                    " max_length=50, pattern=None)]]"
                ),
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="User's name between 2-50 characters",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=str,
            ),
            scores=ParamInfo(
                type_hint=dict[str, list[int | str]],
                type_hint_for_llm="dict[str, list[int | str]]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Complex scoring data structure",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=dict[str, list[int | str]],
            ),
            position=ParamInfo(
                type_hint=tuple[Annotated[float, "x"], Annotated[float, "y"]],
                type_hint_for_llm="tuple[float, float]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Tuple representing x,y coordinates",
                default_value=(0.0, 0.0),
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=tuple[
                    Annotated[float, "x"], Annotated[float, "y"]
                ],
            ),
        ),
        returns=ReturnInfo(
            type_hint=None,
            type_hint_for_llm="None",
            description=None,
        ),
    ),
)


def draw_shapes(
    shapes: list[Drawable],
    canvas: ClassVar[Any],  # type: ignore[misc] # pyright: ignore[reportInvalidTypeForm]
    debug_mode: Final[bool] = False,  # type: ignore[valid-type] # pyright: ignore[reportInvalidTypeForm, reportArgumentType] # noqa: FBT002
) -> None:
    """Draw shapes on a canvas.

    Args:
        shapes: List of drawable objects to render
        canvas: Drawing surface
        debug_mode (bool): Enable debug mode
        scale: Scale factor for shapes (not actually a parameter)

    Returns:
        None: Function draws directly on the canvas
    """


validation_draw_shapes = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            shapes=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=list[Drawable],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            canvas=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=ClassVar[Any],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            debug_mode=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Final[bool],
                description=None,
                default_value=False,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=bool,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=None,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Draw shapes on a canvas.",
        parameters=OrderedDict(
            shapes=ParamInfoFromDocstring(
                raw_type_hint=list[Drawable],
                description="List of drawable objects to render",
                default_value=...,
            ),
            canvas=ParamInfoFromDocstring(
                raw_type_hint=ClassVar[Any],
                description="Drawing surface",
                default_value=...,
            ),
            debug_mode=ParamInfoFromDocstring(
                raw_type_hint="bool",
                description="Enable debug mode",
                default_value=False,
            ),
            scale=ParamInfoFromDocstring(
                raw_type_hint=None,
                description=(
                    "Scale factor for shapes (not actually a parameter)"
                ),
                default_value=None,
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="None",
                raw_type_hint=None,
                description="Function draws directly on the canvas",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="draw_shapes",
        description="Draw shapes on a canvas.",
        parameters=OrderedDict(
            shapes=ParamInfo(
                type_hint=list[Drawable],
                type_hint_for_llm="list[tests.fixtures.raw_functions.Drawable]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="List of drawable objects to render",
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            canvas=ParamInfo(
                type_hint=ClassVar[Any],
                type_hint_for_llm="ClassVar[Any]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Drawing surface",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=Any,
            ),
            debug_mode=ParamInfo(
                type_hint=Final[bool],
                type_hint_for_llm="Final[bool]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Enable debug mode",
                default_value=False,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=bool,
            ),
        ),
        returns=ReturnInfo(
            type_hint=None,
            type_hint_for_llm="None",
            description="None: Function draws directly on the canvas",
        ),
    ),
)


example_handler = field(default_factory=lambda: print)


def process_record(
    record: Record,
    handler: Callable[[Record], None] = example_handler,
) -> None:
    """Process a record using the provided handler function.

    Args:
        record: The record to process
        handler: Function to handle the record, defaults to print
    """


validation_process_record = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            record=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Record,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=Record,
            ),
            handler=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Callable[[Record], None],
                description=None,
                default_value=example_handler,
                is_required=False,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=None,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Process a record using the provided handler function.",
        parameters=OrderedDict(
            record=ParamInfoFromDocstring(
                raw_type_hint=Record,
                description="The record to process",
                default_value=...,
            ),
            handler=ParamInfoFromDocstring(
                raw_type_hint=Callable[[Record], None],
                description="Function to handle the record, defaults to print",
                default_value=example_handler,
            ),
        ),
        returns=[],
    ),
)


def base_transformer(x: int, y: int, scale: float = 1.0) -> tuple[float, float]:
    """Transform two integers using a scaling factor.

    Args:
        x: First input number
        y: Second input number
        scale: Scaling factor to apply

    Returns:
        float: Scaled sum of inputs
        (float): Scaled product
    """
    return ((x + y) * scale, x * y * scale)


validation_base_transformer = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            x=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=int,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
            y=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=int,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
            scale=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=float,
                description=None,
                default_value=1.0,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=float,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=tuple[float, float],
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Transform two integers using a scaling factor.",
        parameters=OrderedDict(
            x=ParamInfoFromDocstring(
                raw_type_hint=int,
                description="First input number",
                default_value=...,
            ),
            y=ParamInfoFromDocstring(
                raw_type_hint=int,
                description="Second input number",
                default_value=...,
            ),
            scale=ParamInfoFromDocstring(
                raw_type_hint=float,
                description="Scaling factor to apply",
                default_value=1.0,
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="float",
                raw_type_hint=None,
                description="Scaled sum of inputs",
            ),
            ReturnInfoFromDocstring(
                name="",
                raw_type_hint="float",
                description="Scaled product",
            ),
        ],
    ),
)


example_extra_args = {"factor": 2.0}


def higher_order_function(
    func: Callable[[int, int], float]
    | Callable[[int, int, float], float]
    | partial[float],
    data: tuple[int, int],
    extra_args: dict[str, Any] = example_extra_args,
) -> float:
    if isinstance(func, partial):
        return func(*data)
    return func(*data, **extra_args)  # type: ignore[call-arg] # pyright: ignore[reportCallIssue]


validation_higher_order_function = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            func=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Callable[[int, int], float]
                | Callable[[int, int, float], float]
                | partial[float],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            data=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=tuple[int, int],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=tuple[int, int],
            ),
            extra_args=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=dict[str, Any],
                description=None,
                default_value=example_extra_args,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=dict[str, Any],
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=float,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description=None,
        parameters=OrderedDict(),
        returns=[],
    ),
)


def process_tree(  # type: ignore[empty-body]
    node: "Tree",
    visitor: Callable[["Tree"], None],
    depth: int = -1,
    path: tuple[str, ...] = (),
) -> list["Tree"]:  # pyright: ignore[reportReturnType]
    """Process a tree structure using a visitor pattern.

    Parameters
    ----------
    node : Tree
        Root node to start processing from
    visitor : callable
        Function to apply to each node
    depth : int, optional
        Maximum depth to traverse, by default -1 (unlimited)
    path : tuple of str
        Current path in the tree, by default ()

    Returns
    -------
    list of Tree
        Processed nodes
    """


validation_process_tree = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            node=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint="Tree",
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            visitor=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Callable[["Tree"], None],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            depth=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=int,
                description=None,
                default_value=-1,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
            path=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=tuple[str, ...],
                description=None,
                default_value=(),
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=tuple[str, ...],
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=list["Tree"],
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Process a tree structure using a visitor pattern.",
        parameters=OrderedDict(
            node=ParamInfoFromDocstring(
                raw_type_hint="Tree",
                description="Root node to start processing from",
                default_value=...,
            ),
            visitor=ParamInfoFromDocstring(
                raw_type_hint="callable",
                description="Function to apply to each node",
                default_value=...,
            ),
            depth=ParamInfoFromDocstring(
                raw_type_hint="int",
                description=(
                    "Maximum depth to traverse, by default -1 (unlimited)"
                ),
                default_value=-1,
            ),
            path=ParamInfoFromDocstring(
                raw_type_hint="tuple of str",
                description="Current path in the tree, by default ()",
                default_value=(),
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="",
                raw_type_hint="list of Tree",
                description="Processed nodes",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="process_tree",
        description="Process a tree structure using a visitor pattern.",
        parameters=OrderedDict(
            node=ParamInfo(
                type_hint="Tree",  # Forward reference in quotes
                type_hint_for_llm="'Tree'",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Root node to start processing from",
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            visitor=ParamInfo(
                type_hint=Callable[
                    ["Tree"], None
                ],  # Forward reference in quotes
                type_hint_for_llm="'callable'",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Function to apply to each node",
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            depth=ParamInfo(
                type_hint=int,
                type_hint_for_llm="'int'",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=(
                    "Maximum depth to traverse, by default -1 (unlimited)"
                ),
                default_value=-1,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=int,
            ),
            path=ParamInfo(
                type_hint=tuple[str, ...],
                type_hint_for_llm="'tuple of str'",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Current path in the tree, by default ()",
                default_value=(),
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=tuple[str, ...],
            ),
        ),
        returns=ReturnInfo(
            type_hint=list["Tree"],  # Forward reference in quotes
            type_hint_for_llm="'list of Tree'",
            description="Processed nodes",
        ),
    ),
)


def ambiguous_none(
    value: int | None,
    fallback: str | list = [],  # type: ignore[type-arg] # noqa: B006
    check: Callable[[], bool] | None = None,
) -> str | None:
    """Process value with fallback options.

    :param value: Input integer or None
    :param fallback: Default value if input is None
    :param check: Optional validation callback
    :return: Processed string or None
    """


validation_ambiguous_none = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            value=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=int | None,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=int | None,
            ),
            fallback=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=str | list,
                description=None,
                default_value=[],
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=str | list,
            ),
            check=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Callable[[], bool] | None,
                description=None,
                default_value=None,
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=None,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=str | None,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Process value with fallback options.",
        parameters=OrderedDict(
            value=ParamInfoFromDocstring(
                raw_type_hint=int | None,
                description="Input integer or None",
                default_value=...,
            ),
            fallback=ParamInfoFromDocstring(
                raw_type_hint=str | list,
                description="Default value if input is None",
                default_value=[],
            ),
            check=ParamInfoFromDocstring(
                raw_type_hint=Callable[[], bool] | None,
                description="Optional validation callback",
                default_value=None,
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="",
                raw_type_hint=None,
                description="Processed string or None",
            ),
        ],
    ),
)


# TODO(lemeb): Use `tuple[*Ts, ...]` once we drop Python 3.10 support.
# CTUS-54
def variadic_generic_function(  # type: ignore[empty-body]
    x: Annotated[tuple[Unpack[Ts], ...], SkipValidation],  # type: ignore[valid-type] # pyright: ignore[reportInvalidTypeForm]
    y: tuple[Unpack[Ts], ...],  # type: ignore[valid-type] # pyright: ignore[reportInvalidTypeForm]
) -> Annotated[tuple[Unpack[Ts], ...], SkipValidation]:  # type: ignore[valid-type] # pyright: ignore[reportInvalidTypeForm] reportReturnType]
    """Process tuples with variable types.

    :param z: First tuple parameter (wrong parameter name)
    :type z: List[Any]
    :param y: Second variadic tuple
    :type y: str
    :returns: Dict[str, Any]
    :rtype: Dict[str, Any]

    This is a badly formatted
    docstring with random indentation issues
        and incorrect parameter info
    """


validation_variadic_generic_function = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            x=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Annotated[tuple[Unpack[Ts], ...], SkipValidation],  # type: ignore[valid-type] # pyright: ignore[reportGeneralTypeIssues, reportInvalidTypeForm]
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            y=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=tuple[Unpack[Ts], ...],  # type: ignore[valid-type] # pyright: ignore[reportGeneralTypeIssues, reportInvalidTypeForm]
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=Annotated[tuple[Unpack[Ts], ...], SkipValidation],  # type: ignore[valid-type]  # pyright: ignore[reportGeneralTypeIssues, reportInvalidTypeForm]
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Process tuples with variable types.",
        parameters=OrderedDict(
            z=ParamInfoFromDocstring(
                raw_type_hint="List[Any]",
                description="First tuple parameter (wrong parameter name)",
                default_value=None,
            ),
            y=ParamInfoFromDocstring(
                raw_type_hint=tuple[Unpack[Ts], ...],  # type: ignore[valid-type] # pyright: ignore[reportGeneralTypeIssues, reportInvalidTypeForm]
                description="Second variadic tuple",
                default_value=...,
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="",
                raw_type_hint=(
                    "Dict[str, Any]  This is a badly formatted docstring with"
                    " random indentation issues and incorrect parameter info"
                ),
                description="Dict[str, Any]",
            ),
        ],
    ),
)


class ActionTest3(Action):
    """Test action class #3"""

    logs: list[tuple[str, int]]

    def __init__(self, *args: ParamType, **kwargs: ParamType) -> None:
        """Initialize the action class."""
        _ = args, kwargs
        self.logs = []

    @Action.function
    def add_record_and_return_average(self, record: tuple[str, int]) -> float:
        """Test action function that adds a record and returns the average.

        Args:
            record: Tuple of name and value to add

        Returns:
            float: Average value of all records
        """
        self.logs.append(record)
        return sum(x[1] for x in self.logs) / len(self.logs)


action3_function_info: OrderedDict[
    str, FunctionInfoFromSignature | FunctionInfoFromDocstring | FunctionInfo
] = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            record=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=tuple[str, int],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=tuple[str, int],
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=float,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description=(
            "Test action function that adds a record and returns the average."
        ),
        parameters=OrderedDict(
            record=ParamInfoFromDocstring(
                raw_type_hint=tuple[str, int],
                description="Tuple of name and value to add",
                default_value=...,
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="float",
                raw_type_hint=None,
                description="Average value of all records",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="action_test3",
        description=(
            "Test action function that adds a record and returns the average."
        ),
        parameters=OrderedDict(
            record=ParamInfo(
                type_hint=tuple[str, int],
                type_hint_for_llm="tuple[str, int]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Tuple of name and value to add",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=tuple[str, int],
            ),
        ),
        returns=ReturnInfo(
            type_hint=float,
            type_hint_for_llm="float",
            description="float: Average value of all records",
        ),
    ),
)

action3_as_cls_method_function_info = copy.deepcopy(action3_function_info)
action3_as_cls_method_function_info[  # type: ignore[union-attr]
    "function_info"
].fn_name = "ActionTest3-add_record_and_return_average"


# TypedDict with Required and NotRequired fields
class UserSettings(TypedDict):
    username: Required[str]  # Must be provided
    email: Required[str]  # Must be provided
    age: NotRequired[int]  # Optional
    preferences: NotRequired[dict[str, str]]  # Optional


# Dataclass example
@dataclass
class Configuration:
    name: str
    version: float
    enabled: bool = True
    tags: list[str] = field(default_factory=list)


# Pydantic model with validators
class Product(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    price: float = Field(..., gt=0, lt=1000000)
    quantity: int = Field(..., ge=0, le=10000)
    sku: str = Field(..., pattern=r"^[A-Z]{2}\d{6}$")


class ProductTypedDict(TypedDict):
    name: str
    price: float
    quantity: int
    sku: str


class Attributes(TypedDict):
    price: float
    quantity: int
    nothing: None  # To test None type hint


class PartiallyUntypedAttributes(TypedDict):
    price: float
    quantity: int
    extra: list  # type: ignore[type-arg] # to test untyped list
    untyped: Any  # to test untyped Any


class NestedProductTypedDict(TypedDict):
    sku: str
    attributes: NotRequired[Attributes]


# Function with no arguments
def get_default_config() -> Configuration:
    """Get the default configuration.

    Returns:
        Configuration: Default configuration object
    """
    return Configuration(name="default", version=1.0)


validation_get_default_config = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(),
        returns=ReturnInfoFromSignature(
            raw_type_hint=Configuration,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Get the default configuration.",
        parameters=OrderedDict(),
        returns=[
            ReturnInfoFromDocstring(
                name="Configuration",
                raw_type_hint=None,
                description="Default configuration object",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="get_default_config",
        description="Get the default configuration.",
        parameters=OrderedDict(),
        returns=ReturnInfo(
            type_hint=Configuration,
            type_hint_for_llm="tests.fixtures.raw_functions.Configuration",
            description="Configuration: Default configuration object",
        ),
    ),
)


# Function with tuple type hints
def process_coordinates(
    points: tuple[float, float, float],
    scale: tuple[float, float, float] = (1.0, 1.0, 1.0),
) -> tuple[float, float, float]:
    """Process 3D coordinates with scaling.

    Args:
        points: Tuple of (x, y, z) coordinates
        scale: Scaling factors for each dimension

    Returns:
        (float): Scaled x coordinate
        (float): Scaled y coordinate
        (float): Scaled z coordinate
    """
    return (points[0] * scale[0], points[1] * scale[1], points[2] * scale[2])


validation_process_coordinates = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            points=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=tuple[float, float, float],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=tuple[float, float, float],
            ),
            scale=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=tuple[float, float, float],
                description=None,
                default_value=(1.0, 1.0, 1.0),
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=tuple[float, float, float],
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=tuple[float, float, float],
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Process 3D coordinates with scaling.",
        parameters=OrderedDict(
            points=ParamInfoFromDocstring(
                raw_type_hint=tuple[float, float, float],
                description="Tuple of (x, y, z) coordinates",
                default_value=...,
            ),
            scale=ParamInfoFromDocstring(
                raw_type_hint=tuple[float, float, float],
                description="Scaling factors for each dimension",
                default_value=(1.0, 1.0, 1.0),
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="",
                raw_type_hint="float",
                description="Scaled x coordinate",
            ),
            ReturnInfoFromDocstring(
                name="",
                raw_type_hint="float",
                description="Scaled y coordinate",
            ),
            ReturnInfoFromDocstring(
                name="",
                raw_type_hint="float",
                description="Scaled z coordinate",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="process_coordinates",
        description="Process 3D coordinates with scaling.",
        parameters=OrderedDict(
            points=ParamInfo(
                type_hint=tuple[float, float, float],
                type_hint_for_llm="tuple[float, float, float]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Tuple of (x, y, z) coordinates",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=tuple[float, float, float],
            ),
            scale=ParamInfo(
                type_hint=tuple[float, float, float],
                type_hint_for_llm="tuple[float, float, float]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Scaling factors for each dimension",
                default_value=(1.0, 1.0, 1.0),
                is_required=False,
                is_json_serializable=True,
                json_serializable_subtype=tuple[float, float, float],
            ),
        ),
        returns=[
            ReturnInfo(
                type_hint=float,
                type_hint_for_llm="float",
                description="Scaled x coordinate",
            ),
            ReturnInfo(
                type_hint=float,
                type_hint_for_llm="float",
                description="Scaled y coordinate",
            ),
            ReturnInfo(
                type_hint=float,
                type_hint_for_llm="float",
                description="Scaled z coordinate",
            ),
        ],
    ),
)


# Function using the TypedDict
def update_user_settings(
    current_settings: UserSettings, updates: dict[str, Any]
) -> UserSettings:
    """Update user settings with new values.

    Args:
        current_settings: Current user settings
        updates: New values to apply

    Returns:
        UserSettings: Updated settings
    """
    return {**current_settings, **updates}  # type: ignore[typeddict-item]


validation_update_user_settings = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            current_settings=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=UserSettings,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=UserSettings,
            ),
            updates=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=dict[str, Any],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=dict[str, Any],
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=UserSettings,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Update user settings with new values.",
        parameters=OrderedDict(
            current_settings=ParamInfoFromDocstring(
                raw_type_hint=UserSettings,
                description="Current user settings",
                default_value=...,
            ),
            updates=ParamInfoFromDocstring(
                raw_type_hint=dict[str, Any],
                description="New values to apply",
                default_value=...,
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="UserSettings",
                raw_type_hint=None,
                description="Updated settings",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="update_user_settings",
        description="Update user settings with new values.",
        parameters=OrderedDict(
            current_settings=ParamInfo(
                type_hint=UserSettings,
                type_hint_for_llm="tests.fixtures.raw_functions.UserSettings",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Current user settings",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=UserSettings,
            ),
            updates=ParamInfo(
                type_hint=dict[str, Any],
                type_hint_for_llm="dict[str, Any]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="New values to apply",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=dict[str, Any],
            ),
        ),
        returns=ReturnInfo(
            type_hint=UserSettings,
            type_hint_for_llm="tests.fixtures.raw_functions.UserSettings",
            description="UserSettings: Updated settings",
        ),
    ),
)


# Function using the Pydantic model
def create_product(product_data: ProductTypedDict) -> Product:
    """Create a new product from data.

    Args:
        product_data: Raw product data

    Returns:
        Product: Validated product instance
    """
    return Product(**product_data)


validation_create_product = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            product_data=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=ProductTypedDict,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=ProductTypedDict,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=Product,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Create a new product from data.",
        parameters=OrderedDict(
            product_data=ParamInfoFromDocstring(
                raw_type_hint=ProductTypedDict,
                description="Raw product data",
                default_value=...,
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="Product",
                raw_type_hint=None,
                description="Validated product instance",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="create_product",
        description="Create a new product from data.",
        parameters=OrderedDict(
            product_data=ParamInfo(
                type_hint=ProductTypedDict,
                type_hint_for_llm="tests.fixtures.raw_functions.ProductTypedDict",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Raw product data",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=ProductTypedDict,
            ),
        ),
        returns=ReturnInfo(
            type_hint=Product,
            type_hint_for_llm="tests.fixtures.raw_functions.Product",
            description="Product: Validated product instance",
        ),
    ),
)


def write_product_to_db(product: Product) -> None:
    """Write a product to the database.

    Args:
        product: Product instance to write
    """


default_product = NestedProductTypedDict(
    sku="AB123456",
    attributes={"price": 99.99, "quantity": 100, "nothing": None},
)


def write_nested_product_to_db(
    product: NestedProductTypedDict = default_product,
) -> None:
    """Write a product to the database.
    Args:
        product: Product instance to write
    """


def write_nested_untyped_product_to_db(
    product: PartiallyUntypedAttributes,
) -> None:
    """Write a product to the database.
    Args:
        product: Product instance to write
    """


def function_with_tuple_return() -> tuple[int, str]:
    """Function with tuple return.

    Returns:
        (tuple[int, str]): Tuple with integer and string
    """
    return 1, "test"


validation_function_with_tuple_return = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(),
        returns=ReturnInfoFromSignature(
            raw_type_hint=tuple[int, str],
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Function with tuple return.",
        parameters=OrderedDict(),
        returns=[
            ReturnInfoFromDocstring(
                name="",
                raw_type_hint="tuple[int, str]",
                description="Tuple with integer and string",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="function_with_tuple_return",
        description="Function with tuple return.",
        parameters=OrderedDict(),
        returns=[
            ReturnInfo(
                type_hint=int,
                type_hint_for_llm="int",
                description=None,
            ),
            ReturnInfo(
                type_hint=str, type_hint_for_llm="str", description=None
            ),
        ],
    ),
)


def function_with_other_tuple_return() -> tuple[int, str]:
    """Function with tuple return.

    Returns:
        (int): An integer
        (str): A string
    """
    return 1, "test"


validation_function_with_other_tuple_return = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(),
        returns=ReturnInfoFromSignature(
            raw_type_hint=tuple[int, str],
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Function with tuple return.",
        parameters=OrderedDict(),
        returns=[
            ReturnInfoFromDocstring(
                name="",
                raw_type_hint="int",
                description="An integer",
            ),
            ReturnInfoFromDocstring(
                name="",
                raw_type_hint="str",
                description="A string",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="function_with_other_tuple_return",
        description="Function with tuple return.",
        parameters=OrderedDict(),
        returns=[
            ReturnInfo(
                type_hint=int,
                type_hint_for_llm="int",
                description="An integer",
            ),
            ReturnInfo(
                type_hint=str,
                type_hint_for_llm="str",
                description="A string",
            ),
        ],
    ),
)


def function_with_fake_tuple_return(arg: tuple[int, str]) -> tuple[int, str]:
    """Function with tuple return.

    Args:
        arg: A tuple

    Returns:
        int: An integer
        str: A string
        bool: A boolean
    """
    return arg


validation_function_with_fake_tuple_return = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            arg=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=tuple[int, str],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=tuple[int, str],
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=tuple[int, str],
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Function with tuple return.",
        parameters=OrderedDict(
            arg=ParamInfoFromDocstring(
                raw_type_hint=tuple[int, str],
                description="A tuple",
                default_value=...,
            ),
        ),
        returns=[
            ReturnInfoFromDocstring(
                name="int",
                raw_type_hint=None,
                description="An integer",
            ),
            ReturnInfoFromDocstring(
                name="str",
                raw_type_hint=None,
                description="A string",
            ),
            ReturnInfoFromDocstring(
                name="bool",
                raw_type_hint=None,
                description="A boolean",
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="function_with_fake_tuple_return",
        description="Function with tuple return.",
        parameters=OrderedDict(
            arg=ParamInfo(
                type_hint=tuple[int, str],
                type_hint_for_llm="tuple[int, str]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="A tuple",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=tuple[int, str],
            ),
        ),
        returns=[
            ReturnInfo(
                type_hint=int,
                type_hint_for_llm="int",
                description=None,
            ),
            ReturnInfo(
                type_hint=str, type_hint_for_llm="str", description=None
            ),
        ],
    ),
)


def function_with_no_tuple_return() -> int:
    """Function with no tuple return.

    Returns:
        int: An integer
        str: A string
        bool: A boolean
    """
    return 0


validation_function_with_no_tuple_return = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(),
        returns=ReturnInfoFromSignature(
            raw_type_hint=int,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Function with no tuple return.",
        parameters=OrderedDict(),
        returns=[
            ReturnInfoFromDocstring(
                name="int", raw_type_hint=None, description="An integer"
            ),
            ReturnInfoFromDocstring(
                name="str", raw_type_hint=None, description="A string"
            ),
            ReturnInfoFromDocstring(
                name="bool", raw_type_hint=None, description="A boolean"
            ),
        ],
    ),
    function_info=FunctionInfo(
        fn_name="function_with_no_tuple_return",
        description="Function with no tuple return.",
        parameters=OrderedDict(),
        returns=ReturnInfo(
            type_hint=int,
            type_hint_for_llm="int",
            description="An integer A string A boolean",
        ),
    ),
)


class FunctionWithTupleArg(Action):
    strict_mode: bool = False

    @Action.function
    def process_data(self, data: tuple[int, str]) -> None:
        """Process data tuple.

        Args:
            data: Tuple with integer and string
        """


validation_function_with_tuple_arg = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            data=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=tuple[int, str],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=tuple[int, str],
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=None,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Process data tuple.",
        parameters=OrderedDict(
            data=ParamInfoFromDocstring(
                raw_type_hint=tuple[int, str],
                description="Tuple with integer and string",
                default_value=...,
            ),
        ),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="FunctionWithTupleArg-process_data",
        description="Process data tuple.",
        parameters=OrderedDict(
            data=ParamInfo(
                type_hint=tuple[int, str],
                type_hint_for_llm="tuple[int, str]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Tuple with integer and string",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=tuple[int, str],
            ),
        ),
        returns=ReturnInfo(
            type_hint=None,
            type_hint_for_llm="None",
            description=None,
        ),
    ),
)


def function_with_generic_dict(x: dict[str, Any]) -> None:
    """Function with generic dict.

    Args:
        x: Generic dict
    """


class NotJSONSerializable(TypedDict):
    x: int
    y: pd.DataFrame


def function_with_not_json_serializable_dict(
    x: NotJSONSerializable,
    y: Final[NotJSONSerializable],  # type: ignore[valid-type]
    z: NotJSONSerializable | None,
) -> None:
    """Function with not JSON-serializable dict.

    Args:
        x: Not JSON-serializable dict
        y: Not JSON-serializable dict
        z: Optional[Not JSON-serializable dict]
    """


validation_function_with_not_json_serializable_dict = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            x=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=NotJSONSerializable,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            y=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Final[NotJSONSerializable],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            z=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=Optional[NotJSONSerializable],
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=None,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=None,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Function with not JSON-serializable dict.",
        parameters=OrderedDict(
            x=ParamInfoFromDocstring(
                raw_type_hint=NotJSONSerializable,
                description="Not JSON-serializable dict",
                default_value=...,
            ),
            y=ParamInfoFromDocstring(
                raw_type_hint=Final[NotJSONSerializable],
                description="Not JSON-serializable dict",
                default_value=...,
            ),
            z=ParamInfoFromDocstring(
                raw_type_hint=Optional[NotJSONSerializable],
                description="Optional[Not JSON-serializable dict]",
                default_value=...,
            ),
        ),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="function_with_not_json_serializable_dict",
        description="Function with not JSON-serializable dict.",
        parameters=OrderedDict(
            x=ParamInfo(
                type_hint=NotJSONSerializable,
                type_hint_for_llm="tests.fixtures.raw_functions.NotJSONSerializable",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Not JSON-serializable dict",
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            y=ParamInfo(
                type_hint=Final[NotJSONSerializable],
                type_hint_for_llm="Final[tests.fixtures.raw_functions.NotJSONSerializable]",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Not JSON-serializable dict",
                default_value=...,
                is_required=True,
                is_json_serializable=False,
                json_serializable_subtype=...,
            ),
            z=ParamInfo(
                type_hint=Optional[NotJSONSerializable],
                type_hint_for_llm=(
                    "tests.fixtures.raw_functions.NotJSONSerializable | None"
                ),
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="Optional[Not JSON-serializable dict]",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=None,
            ),
        ),
        returns=ReturnInfo(
            type_hint=None,
            type_hint_for_llm="None",
            description=None,
        ),
    ),
)


def function_with_datetime_arg(x: datetime.datetime) -> None:
    """Function with datetime argument.

    Args:
        x: A datetime object
    """


validation_function_with_datetime_arg = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            x=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=datetime.datetime,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=datetime.datetime,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=None,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Function with datetime argument.",
        parameters=OrderedDict(
            x=ParamInfoFromDocstring(
                raw_type_hint=datetime.datetime,
                description="A datetime object",
                default_value=...,
            ),
        ),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="function_with_datetime_arg",
        description="Function with datetime argument.",
        parameters=OrderedDict(
            x=ParamInfo(
                type_hint=datetime.datetime,
                type_hint_for_llm="datetime.datetime",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description="A datetime object",
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=datetime.datetime,
            ),
        ),
        returns=ReturnInfo(
            type_hint=None,
            type_hint_for_llm="None",
            description=None,
        ),
    ),
)


def simple_untyped_func(x):  # type: ignore[no-untyped-def]  # noqa:  ANN001, ANN201
    pass


class AStringEnum(str, Enum):
    A = "a"
    B = "b"


def fn_with_enum_arg(x: AStringEnum) -> None:
    """Function with enum argument."""


validation_fn_with_enum_arg = OrderedDict(
    function_info_from_sig=FunctionInfoFromSignature(
        parameters=OrderedDict(
            x=ParamInfoFromSignature(
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                raw_type_hint=AStringEnum,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=AStringEnum,
            ),
        ),
        returns=ReturnInfoFromSignature(
            raw_type_hint=None,
            description=None,
        ),
    ),
    function_info_from_ds=FunctionInfoFromDocstring(
        description="Function with enum argument.",
        parameters=OrderedDict(),
        returns=[],
    ),
    function_info=FunctionInfo(
        fn_name="fn_with_enum_arg",
        description="Function with enum argument.",
        parameters=OrderedDict(
            x=ParamInfo(
                type_hint=AStringEnum,
                type_hint_for_llm="<enum 'AStringEnum'>",
                kind=ParamKind.POSITIONAL_OR_KEYWORD,
                description=None,
                default_value=...,
                is_required=True,
                is_json_serializable=True,
                json_serializable_subtype=AStringEnum,
            ),
        ),
        returns=ReturnInfo(
            type_hint=None,
            type_hint_for_llm="None",
            description=None,
        ),
    ),
)


all_functions = [
    simple_func_0,
    calculate_score,
    process_user_data,
    transform_data,
    transform_data2,
    analyze_numeric_data,
    batch_process,
    create_pipeline,
    complex_annotations,
    draw_shapes,
    process_record,
    base_transformer,
    higher_order_function,
    process_tree,
    ambiguous_none,
    variadic_generic_function,
    get_default_config,
    process_coordinates,
    update_user_settings,
    create_product,
    write_product_to_db,
    write_nested_product_to_db,
    write_nested_untyped_product_to_db,
    function_with_tuple_return,
    function_with_other_tuple_return,
    function_with_fake_tuple_return,
    function_with_generic_dict,
    function_with_not_json_serializable_dict,
    function_with_datetime_arg,
    simple_untyped_func,
    fn_with_enum_arg,
]

# TODO(lemeb): More test cases, including:
# * A TypedDict (with NotRequired, Required, etc.)
# * A dataclass
# * A function that doesn't take any arguments
# * A tuple!
# * A BaseModel with things like `gt`, `lt`, etc.
# CTUS-44
