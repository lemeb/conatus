from conatus.actions.action import Action
from conatus.actions.param import ActionParam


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


def test_action() -> None:
    """Test the Action class."""
    action_param = ActionParam(
        name="test",
        type=str,
        required=True,
        implicit=False,
        description="This is a test.",
    )
    action = Action(
        pythonic_name="test_action",
        inputs=[action_param],
        outputs=[action_param],
    )
    assert action.pythonic_name == "test_action"
    assert action.inputs == [action_param]
    assert action.outputs == [action_param]
