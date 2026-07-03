"""Tests for the runtime process variables."""

import os
from collections import Counter, OrderedDict

import pytest

from conatus_core.runtime.state import RuntimeState
from conatus_core.runtime.variable import (
    RuntimeVariable,
)

os.environ["OPENAI_API_KEY"] = "fake"

################################################################################
# NORMALIZATION TESTS
################################################################################


def test_normalize_starting_variables() -> None:
    cleaned_vars, counter = RuntimeState.normalize_starting_variables(
        starting_variables=[
            {"name": "var1", "value": 1},
            {"name": "var2", "value": 2},
        ]
    )
    assert cleaned_vars == OrderedDict(
        [
            (
                "dict_0",
                RuntimeVariable(
                    name="dict_0",
                    value={"name": "var1", "value": 1},
                    imported=True,
                ),
            ),
            (
                "dict_1",
                RuntimeVariable(
                    name="dict_1",
                    value={"name": "var2", "value": 2},
                    imported=True,
                ),
            ),
        ]
    )

    assert counter == Counter({"dict": 1})


def test_normalize_inputs() -> None:
    # With a singleton
    cleaned_vars, counter, input_types = (
        RuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs=list[str],
            kind_of_in_outputs="input_types",
        )
    )
    assert cleaned_vars == OrderedDict({"list_0": list[str]})
    assert counter == Counter({"list": 0})
    assert input_types == "singleton"

    # With a list
    cleaned_vars, counter, input_types = (
        RuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs=[None, str],
            kind_of_in_outputs="input_types",
        )
    )
    assert cleaned_vars == OrderedDict({"none_0": None, "str_0": str})
    assert counter == Counter({"none": 0, "str": 0})
    assert input_types == "list"


def test_normalize_outputs() -> None:
    outputs = {"output_name": list[tuple[str, int]]}
    cleaned_vars, counter, input_types = (
        RuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs=outputs,
            kind_of_in_outputs="output_types",
        )
    )
    assert cleaned_vars == OrderedDict(outputs)
    assert counter == Counter()
    assert input_types == "dict"


################################################################################
# STARTING VARIABLES PROCESSING TESTS
################################################################################


def test_process_starting_variables() -> None:
    cleaned_vars, counter, input_types = (
        RuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs={"var1": 2},
            kind_of_in_outputs="starting_variables",
        )
    )
    assert cleaned_vars == OrderedDict(
        {"var1": RuntimeVariable("var1", 2, imported=True)}
    )
    assert counter == Counter()
    assert input_types == "dict"


def test_process_starting_variables_with_expected_input_types() -> None:
    cleaned_vars, counter, input_types = (
        RuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs={"var1": 2},
            kind_of_in_outputs="starting_variables",
            expected_input_types=OrderedDict({"var1": int | str}),
        )
    )
    assert cleaned_vars == OrderedDict(
        {"var1": RuntimeVariable("var1", 2, imported=True, type_hint=int | str)}
    )
    assert counter == Counter()
    assert input_types == "dict"


def test_process_starting_variables_with_wrong_expected_input_types() -> None:
    with pytest.raises(
        ValueError,
        match=("Starting variables and expected input types do not match"),
    ):
        _ = RuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs={"var1": 2},
            kind_of_in_outputs="starting_variables",
            expected_input_types=OrderedDict({"var1": int | str, "var2": int}),
        )


def test_process_starting_variables_with_expected_input_types_list() -> None:
    cleaned_vars, counter, input_types = (
        RuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs=[2, 3],
            kind_of_in_outputs="starting_variables",
            expected_input_types=OrderedDict({"var1": int | str, "var2": int}),
        )
    )
    assert cleaned_vars == OrderedDict(
        {
            "var1": RuntimeVariable(
                "var1", 2, imported=True, type_hint=int | str
            ),
            "var2": RuntimeVariable("var2", 3, imported=True, type_hint=int),
        }
    )
    assert counter == Counter()
    assert input_types == "list"


def test_process_starting_variables_with_wrong_expected_input_types_list() -> (
    None
):
    with pytest.raises(
        ValueError,
        match=("Starting variables and expected input types do not match"),
    ):
        _ = RuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs=[2, 3],
            kind_of_in_outputs="starting_variables",
            expected_input_types=OrderedDict(
                {"var1": int | str, "var2": int, "var3": int}
            ),
        )
