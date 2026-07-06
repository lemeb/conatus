"""Tests for passive actions (CTUS-73).

A passive action (see [`Action.passive`][toolslurp.action.Action.passive])
exists to inform the model about the state of the world mid-run. Its result
is surfaced to the model like any other result, but the step is excluded
from the generated, model-free code -- unless a recorded step references one
of its return variables, in which case dropping it would produce broken code.
"""

from conatus_core.runtime.instruction import RuntimeJSONInstruction
from conatus_core.runtime.runtime import Runtime
from conatus_core.tasks.config import TaskConfig
from toolslurp.decorators import action


@action(passive=True)
def peek(text: str) -> str:
    """Describe the text, for diagnostic purposes.

    Args:
        text: The text to describe.

    Returns:
        A description of the text.
    """
    return f"peeked: {text}"


@action
def shout(text: str) -> str:
    """Uppercase the text.

    Args:
        text: The text to uppercase.

    Returns:
        The text in upper case.
    """
    return text.upper()


def _make_runtime() -> Runtime:
    return Runtime(actions=[peek, shout], config=TaskConfig())


def test_passive_action_executes_and_result_reaches_model() -> None:
    """A passive action runs normally and its result is surfaced."""
    runtime = _make_runtime()
    runtime.state.step_count += 1
    success, response = runtime.run_json_instruction("peek", {"text": "hello"})
    assert success
    assert response.success

    # The result is stored as a variable, and surfaced to the model like the
    # result of any other action.
    assert runtime.variables["str_0"].value == "peeked: hello"
    assert response.modified_variables == ["str_0"]

    # The instruction is recorded in the history, flagged as passive.
    instruction = runtime.state.last_step.instructions[-1]
    assert isinstance(instruction, RuntimeJSONInstruction)
    assert instruction.passive
    assert instruction.returns == [("str_0", str)]

    # The step is still visible when explicitly asked for (e.g. when showing
    # the model the step it just executed).
    step_code = runtime.state.last_step.code(include_passive=True)
    assert step_code is not None
    assert "peek(text='hello')" in step_code


def test_passive_step_excluded_from_code_but_normal_step_recorded() -> None:
    """`RuntimeState.code` omits passive steps; normal steps stay."""
    runtime = _make_runtime()
    runtime.state.step_count += 1
    success, _ = runtime.run_json_instruction("peek", {"text": "hello"})
    assert success
    runtime.state.step_count += 1
    success, _ = runtime.run_json_instruction("shout", {"text": "hi"})
    assert success

    assert runtime.state.code() == (
        "# Step 0 -- No variables imported\n\n"
        "# Step 2\n"
        "str_1: str = shout(text='hi')"
    )


def test_passive_step_kept_when_result_used_by_json_instruction() -> None:
    """A passive step whose result feeds a later action must be emitted."""
    runtime = _make_runtime()
    runtime.state.step_count += 1
    success, _ = runtime.run_json_instruction("peek", {"text": "hello"})
    assert success
    # The `run` loop refreshes the compatibility matrix after every
    # instruction; do the same so `str_0` is resolvable by reference.
    runtime.update_action_availability_and_compatibility_matrix()
    runtime.state.step_count += 1
    success, _ = runtime.run_json_instruction(
        "shout", {"text": "<<var:str_0>>"}
    )
    assert success

    assert runtime.state.code() == (
        "# Step 0 -- No variables imported\n\n"
        "# Step 1\n"
        "str_0: str = peek(text='hello')\n"
        "# Step 2\n"
        "str_1: str = shout(text=str_0)"
    )


def test_passive_step_kept_when_result_used_by_python_snippet() -> None:
    """A passive result referenced by a Python snippet keeps the step."""
    runtime = _make_runtime()
    runtime.state.step_count += 1
    success, _ = runtime.run_json_instruction("peek", {"text": "hello"})
    assert success
    runtime.state.step_count += 1
    assert runtime.run_code_instruction("final = str_0 + '!'")

    assert runtime.state.code() == (
        "# Step 0 -- No variables imported\n\n"
        "# Step 1\n"
        "str_0: str = peek(text='hello')\n"
        "# Step 2\n"
        "final = str_0 + '!'"
    )
