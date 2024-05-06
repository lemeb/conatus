import pytest
from pydantic import ValidationError

from conatus.actions.action import BaseAction
from conatus.actions.param import ActionIn, ActionOut, ActionParam


def test_action_param() -> None:
    """Test the ActionParam class."""
    action_param = ActionParam(
        name="test",
        type=str,
        required=True,
        implicit=False,
        description="This is a test.",
    )
    assert action_param.name == "test"
    assert action_param.type == str
    assert action_param.required
    assert not action_param.implicit
    assert action_param.description == "This is a test."


def test_passing_action_param() -> None:
    """Create a simple Action object where input == output."""
    action_param = ActionParam(
        name="a_string",
        type=str,
        required=True,
        implicit=False,
        description="I'm just a string!",
    )
    action = BaseAction(
        pythonic_name="test_action_simple",
        inputs=ActionIn(action_param),
        outputs=ActionOut(action_param),
    )
    assert action.pythonic_name == "test_action_simple"
    assert action.inputs.inputs == [action_param]
    assert action.outputs.outputs == [action_param]


def test_passing_action_param_as_list() -> None:
    """Create a simple Action object with 2 inputs."""
    action_param = ActionParam(
        name="a_string",
        type=str,
        required=True,
        implicit=False,
        description="I'm just a string!",
    )
    action_param2 = ActionParam(
        name="an_int",
        type=int,
        required=False,
        implicit=True,
        description="I'm just an int!",
    )
    action = BaseAction(
        pythonic_name="test_action_less_simple",
        inputs=ActionIn([action_param, action_param2]),
        outputs=ActionOut([action_param]),
    )
    assert action.pythonic_name == "test_action_less_simple"
    assert action.inputs.inputs == [action_param, action_param2]
    assert action.outputs.outputs == [action_param]


def test_failing_action_because_same_params_in() -> None:
    """An Action should have distinct input parameters."""
    action_param = ActionParam(
        name="param",
        type=str,
        required=True,
        implicit=False,
        description="This is a param.",
    )
    action_param2 = ActionParam(
        name="param",
        type=int,
        required=False,
        implicit=True,
        description="Different param, same name",
    )
    with pytest.raises(ValidationError):
        _ = BaseAction(
            pythonic_name="test_action",
            inputs=ActionIn([action_param, action_param2]),
            outputs=ActionOut([action_param]),
        )


def test_failing_action_because_same_params_out() -> None:
    """An Action should have distinct output parameters."""
    action_param = ActionParam(
        name="param",
        type=str,
        required=True,
        implicit=False,
        description="This is a param.",
    )
    action_param2 = ActionParam(
        name="param",
        type=int,
        required=False,
        implicit=True,
        description="Different param, same name",
    )
    with pytest.raises(ValidationError):
        _ = BaseAction(
            pythonic_name="test_action",
            inputs=ActionIn([action_param]),
            outputs=ActionOut([action_param, action_param2]),
        )


def test_call_action_execute() -> None:
    """
    Verifies that the execute method is not
    implemented in the base Action class.
    """
    action = BaseAction(
        pythonic_name="empty_action",
        inputs=ActionIn([]),
        outputs=ActionOut([]),
    )
    with pytest.raises(NotImplementedError):
        action.execute(ActionIn([]))


def test_call_action_setup() -> None:
    """Checks that setup returns self."""
    action = BaseAction(
        pythonic_name="empty_action",
        inputs=ActionIn([]),
        outputs=ActionOut([]),
    )
    assert action.setup() == action


def test_call_action_setup_and_execute() -> None:
    """Checks that setup returns self and execute raises NotImplementedError."""
    action = BaseAction(
        pythonic_name="empty_action",
        inputs=ActionIn([]),
        outputs=ActionOut([]),
    )
    with pytest.raises(NotImplementedError):
        assert action.setup().execute(ActionIn([])) == ActionOut([])
