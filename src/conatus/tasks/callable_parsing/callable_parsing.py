"""Utilities for parsing callables."""

from __future__ import annotations

import sys
from collections import OrderedDict
from types import NoneType
from typing import TYPE_CHECKING, Any, ParamSpec, cast

from conatus.actions.utils.function_info_types import ParamKind
from conatus.actions.utils.schema_extraction import extract_function_info
from conatus.runtime.state import RuntimeState
from conatus_common._types import ParamType, TypeOfType

if TYPE_CHECKING:
    from collections.abc import Callable

    from conatus.actions.utils.function_info_types import ParamKind


# TypeVar(..., default=...) is only available in Python 3.13 and later.
if sys.version_info >= (3, 13):
    from typing import TypeVar  # pyright: ignore[reportUnreachable]
else:  # pragma: no cover
    from typing_extensions import TypeVar

Ps = ParamSpec("Ps")
"""Type variable for the task parameters (or inputs)."""

R = TypeVar("R", bound=ParamType)
"""Type variable for the task result."""


def parse_callable_for_task(
    fn: Callable[Ps, R],
) -> tuple[
    str,
    str,
    OrderedDict[str, tuple[TypeOfType, ParamKind, bool, str]],
    OrderedDict[str, tuple[TypeOfType, str]],
]:
    """Parse the callable for the task.

    Returns:
        (str): The name of the task.
        (str): The description of the task.
        (dict[str, tuple[TypeOfType, ParamKind, bool, str]]): The inputs of the
            task with their type, kind (positional, keyword, or
            positional-only), whether they are required, and the description
            of the parameter.
        (dict[str, TypeOfType]): The outputs of the task.
    """
    function_info = extract_function_info(fn)
    outputs: OrderedDict[str, tuple[TypeOfType, str]]
    if not isinstance(function_info.returns, list):
        if function_info.returns.type_hint in {None, NoneType}:
            outputs = OrderedDict[str, tuple[TypeOfType, str]]()
        elif function_info.returns.type_hint == Any:
            outputs = OrderedDict({"result": (Any, "The result of the task.")})
        else:
            outputs = OrderedDict(
                {
                    "result": (
                        function_info.returns.type_hint,
                        function_info.returns.description or "",
                    )
                }
            )
    else:
        raw_outputs = cast(
            "OrderedDict[str, TypeOfType]",
            RuntimeState._process_list(  # noqa: SLF001 # pyright: ignore[reportPrivateUsage]
                in_or_outputs=[
                    return_.type_hint for return_ in function_info.returns
                ],
                kind_of_in_outputs="output_types",
                max_var_repr_len=None,
                expected_input_types=None,
            )[0],
        )
        outputs = OrderedDict(
            {
                name: (output_type, return_info.description or "")
                for (name, output_type), return_info in zip(
                    raw_outputs.items(), function_info.returns, strict=True
                )
            }
        )
    inputs = OrderedDict(
        {
            param_name: (
                param_info.type_hint,
                param_info.kind,
                param_info.is_required,
                param_info.description or "<no description>",
            )
            for param_name, param_info in function_info.parameters.items()
        }
    )
    description = function_info.description or ""
    return fn.__name__, description, inputs, outputs
