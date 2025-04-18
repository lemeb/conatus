"""Test the RuntimeVariable class."""

import os
from typing import override

import pytest

from conatus.actions.preloaded.html_actions import html_find_all
from conatus.runtime.state import RuntimeState
from conatus.runtime.variable import (
    LLMImageReprProvider,
    RuntimeVariable,
)
from conatus.tasks.default import Task

os.environ["OPENAI_API_KEY"] = "fake"

################################################################################
# RESERVED NAME VALIDATION
################################################################################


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
        _ = Task(  # pyright: ignore[reportUnknownVariableType]
            "Get all the links from the page",
            name="test",
            inputs={"write": list[str]},
            actions=[html_find_all],
        )


################################################################################
# TYPE STRING NORMALIZATION
################################################################################


def test_normalize_type_str() -> None:
    assert (
        RuntimeVariable._convert_type_str_to_potential_var_name(  # pyright: ignore[reportPrivateUsage]
            "Annotated[str, int]"
        )
        == "Annotated_str__int_"
    )


################################################################################
# UPDATE TESTS
################################################################################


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


################################################################################
# REPR TESTS
################################################################################


def test_runtime_variable_repr() -> None:
    """Test the string representation of RuntimeVariable."""
    # Test basic repr with no image data
    var = RuntimeVariable(
        name="test_var",
        value=42,
        type_hint=int,
        imported=False,
    )
    expected_repr = (
        "RuntimeVariable("
        "name=test_var, "
        "value=42, "
        "type_hint=<class 'int'>, "
        "imported=False, "
        "value_repr_history=[(0, 42, None)]"
        ")"
    )
    assert repr(var) == expected_repr

    # Test repr with image data
    class ImageProvider(LLMImageReprProvider):
        @override
        def llm_image_repr(self) -> tuple[str, str]:
            return "test image", "base64_image_data"

    var = RuntimeVariable(
        name="image_var",
        value=ImageProvider(),
        type_hint=ImageProvider,
        imported=True,
    )
    expected_repr = (
        "RuntimeVariable("
        "name=image_var, "
        "value=test image, "
        "type_hint=<class "
        "'tests.runtime.test_variable.test_runtime_"
        "variable_repr.<locals>.ImageProvider'>, "
        "imported=True, "
        "value_repr_history=[(0, test image, <b64img_str>)]"
        ")"
    )
    assert repr(var) == expected_repr

    # Test repr with multiple history entries
    var = RuntimeVariable(
        name="history_var",
        value="initial",
        type_hint=str,
        imported=False,
    )
    _ = var.update("updated", step=1)  # Assign result to _ to silence linter
    expected_repr = (
        "RuntimeVariable("
        "name=history_var, "
        "value='updated', "
        "type_hint=<class 'str'>, "
        "imported=False, "
        "value_repr_history=[(0, 'initial', None), (1, 'updated', None)]"
        ")"
    )
    assert repr(var) == expected_repr
