"""Test the RuntimeVariable class."""
# pyright: reportPrivateUsage=false

import os
from collections import Counter, OrderedDict

import pytest

from conatus.actions.preloaded.html_actions import html_find_all
from conatus.agents.default import StrictlyTypedAgent
from conatus.runtime.state import RuntimeState
from conatus.runtime.variable import RuntimeVariable

os.environ["OPENAI_API_KEY"] = "fake"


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
    cleaned_vars, counter, input_types = (
        RuntimeState.process_unstructured_inputs_or_outputs(
            in_or_outputs=list[str],
            kind_of_in_outputs="input_types",
        )
    )
    assert cleaned_vars == OrderedDict({"list_0": list[str]})
    assert counter == Counter({"list": 0})
    assert input_types == "singleton"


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


def test_fail_inputs_python_built_in() -> None:
    with pytest.raises(
        ValueError,
        match=(
            r"The name of this variable \('list'\) "
            "overrides a Python built-in name"
        ),
    ):
        _ = RuntimeState.process_unstructured_inputs_or_outputs(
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
        _ = RuntimeState.process_unstructured_inputs_or_outputs(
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
        RuntimeVariable._convert_type_str_to_potential_var_name(
            "Annotated[str, int]"
        )
        == "Annotated_str__int_"
    )


def test_runtime_variable_update() -> None:
    var = RuntimeVariable("var", 0)
    modified = var.update(1, step=1)
    assert modified
    assert var.value == 1
    assert var.value_repr == ("1", None)
    assert var.value_repr_history == [(0, ("0", None)), (1, ("1", None))]


def test_runtime_variable_update_skip_if_equal() -> None:
    raw_list: list[int] = []
    var_list = RuntimeVariable("var_list", raw_list)
    raw_list.append(1)
    modified = var_list.update(raw_list, step=1)
    assert modified
    assert var_list.value == [1]
    assert var_list.value_repr == ("[1]", None)
    assert var_list.value_repr_history == [
        (0, ("[]", None)),
        (1, ("[1]", None)),
    ]

    modified = var_list.update(raw_list, step=2, skip_if_equal=True)
    assert not modified
    assert var_list.value == [1]
    assert var_list.value_repr == ("[1]", None)
    assert var_list.value_repr_history == [
        (0, ("[]", None)),
        (1, ("[1]", None)),
    ]

    raw_list.append(2)
    modified = var_list.update(raw_list, step=3)
    assert modified
    assert var_list.value == [1, 2]
    assert var_list.value_repr == ("[1, 2]", None)
    assert var_list.value_repr_history == [
        (0, ("[]", None)),
        (1, ("[1]", None)),
        (3, ("[1, 2]", None)),
    ]

    assert var_list.repr_at_step(step=0) == ("[]", None)
    assert var_list.repr_at_step(step=1) == ("[1]", None)
    assert var_list.repr_at_step(step=2) == ("[1]", None)
    assert var_list.repr_at_step(step=3) == ("[1, 2]", None)
    assert var_list.repr_at_step(step=-1) == ("[1, 2]", None)
