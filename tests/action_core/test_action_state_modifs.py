"""Testing the modification of the state of an action."""

from collections import OrderedDict

from conatus import action
from conatus_core.runtime.runtime import Runtime
from conatus_core.runtime.variable import RuntimeVariable
from conatus_llm.inputs_outputs.tool_calls import AIToolCall
from toolslurp.action import Action


class JustModify(Action):
    """Do nothing."""

    @Action.function
    def just_modify(self, var: str) -> None:
        """Do nothing.

        Args:
            var: The variable to modify.
        """
        self.force_variable_update(var)
        # We also test without a variable
        self.force_variable_update("not_the_var")


def test_force_variable_update() -> None:
    runtime = Runtime(
        actions=[JustModify(direct_execute=False)],
        starting_variables={"var": "value"},
    )
    _ = runtime.run(code_snippets=["just_modify(var)"])
    assert runtime.variables["var"].value_repr_history == [
        (0, ("'value'", None)),
        (1, ("'value'", None)),
    ]


@action(force_update_on="y")
def multiply_lists_by_10(x: list[int], y: list[int] | None = None) -> None:
    """Fake action that does nothing,"""
    for i, item in enumerate(x):
        x[i] = item * 10
    if y is not None:
        for i, item in enumerate(y):
            y[i] = item * 10


def test_force_variable_update_not_the_arg() -> None:
    """Test that force_update_on properly updates the runtime state."""
    runtime = Runtime(actions=[multiply_lists_by_10])
    success, _ = runtime.run_json_instruction(
        action_name="multiply_lists_by_10",
        arguments={"x": [1]},
    )
    assert success is True
    assert runtime.variables == OrderedDict()


def test_force_variable_update_other_args() -> None:
    """Test that force_update_on properly updates the runtime state."""
    runtime = Runtime(actions=[multiply_lists_by_10])
    success, _ = runtime.run_json_instruction(
        action_name="multiply_lists_by_10",
        arguments={"x": [1], "y": [2]},
    )
    assert success is True
    assert runtime.variables == OrderedDict(
        {
            "list_0": RuntimeVariable(
                name="list_0",
                value=[20],
                type_hint=list,
                imported=False,
            )
        }
    )


def test_force_variable_update_preexisting_variable() -> None:
    """Test that force_update_on properly updates the runtime state."""
    runtime = Runtime(
        actions=[multiply_lists_by_10],
        starting_variables={"y": [10]},
    )
    success, _ = runtime.run(
        tool_calls=[
            AIToolCall(
                name="multiply_lists_by_10",
                returned_arguments={"x": [1], "y": "<<var:y>>"},
            )
        ]
    )
    assert success is True
    assert runtime.variables.keys() == {"y"}
    assert runtime.variables["y"].value_repr_history == [
        (0, ("[10]", None)),
        (1, ("[100]", None)),
    ]


def test_force_variable_update_no_runtime() -> None:
    """Test that force_variable_update works when there is no runtime."""
    action = JustModify(direct_execute=False)
    ret_val = action.force_variable_update("var")  # type: ignore[func-returns-value]
    assert ret_val is None
