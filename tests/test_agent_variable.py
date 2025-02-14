"""Test the AgentVariable class."""
# pyright: reportPrivateUsage=false

import os
from collections import Counter, OrderedDict

import pytest

from conatus.actions.preloaded.html_actions import html_find_all
from conatus.agents.default import StrictlyTypedAgent
from conatus.runtime.state import AgentRuntimeState
from conatus.runtime.variable import AgentVariable

os.environ["OPENAI_API_KEY"] = "fake"


def test_normalize_starting_variables() -> None:
    cleaned_vars, counter = AgentRuntimeState.normalize_starting_variables(
        starting_variables=[
            {"name": "var1", "value": 1},
            {"name": "var2", "value": 2},
        ]
    )
    assert cleaned_vars == OrderedDict(
        [
            (
                "dict_0",
                AgentVariable(
                    name="dict_0",
                    value={"name": "var1", "value": 1},
                    imported=True,
                ),
            ),
            (
                "dict_1",
                AgentVariable(
                    name="dict_1",
                    value={"name": "var2", "value": 2},
                    imported=True,
                ),
            ),
        ]
    )

    assert counter == Counter({"dict": 2})


def test_normalize_inputs() -> None:
    cleaned_vars, counter, input_types = (
        AgentRuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs=list[str],
            kind_of_in_outputs="input_types",
        )
    )
    assert cleaned_vars == OrderedDict({"list_0": list[str]})
    assert counter == Counter({"list": 1})
    assert input_types == "singleton"


def test_normalize_outputs() -> None:
    outputs = {"output_name": list[tuple[str, int]]}
    cleaned_vars, counter, input_types = (
        AgentRuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs=outputs,
            kind_of_in_outputs="output_types",
        )
    )
    assert cleaned_vars == OrderedDict(outputs)
    assert counter == Counter()
    assert input_types == "dict"


def test_fail_inputs_python_built_in() -> None:
    with pytest.raises(
        ValueError,
        match=(
            r"The name of this variable \('list'\) "
            "overrides a Python built-in name"
        ),
    ):
        _ = AgentRuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs={"list": list[str]},
            kind_of_in_outputs="input_types",
        )


def test_fail_outputs_ctus_reserved() -> None:
    with pytest.raises(
        ValueError,
        match=(
            r"The name of this variable \('terminate'\) "
            "overrides a Conatus reserved name"
        ),
    ):
        _ = AgentRuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs={"terminate": list[str]},
            kind_of_in_outputs="output_types",
        )


def test_fail_outputs_with_write_keyword_argument() -> None:
    with pytest.raises(
        ValueError,
        match=(
            r"The name of this variable \('write'\) overrides"
            " a Conatus reserved name"
        ),
    ):
        _ = StrictlyTypedAgent(
            task="Get all the links from the page",
            inputs={"write": list[str]},
            actions=[html_find_all],
        )


def test_normalize_type_str() -> None:
    assert (
        AgentVariable._convert_type_str_to_potential_var_name(
            "Annotated[str, int]"
        )
        == "Annotated_str__int_"
    )
