import logging

import pytest
from pydantic import ValidationError
from pydantic.main import BaseModel

from conatus.actions.actionv1 import BaseAction, make_action
from conatus.actions.param import ActionIn, ActionOut, ActionParam
from conatus.utils.errors import ActionParamValidationError

logger = logging.getLogger("conatus")


def test_action_param() -> None:
    """Test the ActionParam class."""
    action_param = ActionParam(
        name="test",
        type_=str,
        required=True,
        implicit=False,
        description="This is a test.",
    )
    assert action_param.name == "test"
    assert action_param.type_ is str
    assert action_param.required
    assert not action_param.implicit
    assert action_param.description == "This is a test."


def test_passing_action_param() -> None:
    """Create a simple Action object where input == output."""
    action_param = ActionParam(
        name="a_string",
        type_=str,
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
        type_=str,
        required=True,
        implicit=False,
        description="I'm just a string!",
    )
    action_param2 = ActionParam(
        name="an_int",
        type_=int,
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
        type_=str,
        required=True,
        implicit=False,
        description="This is a param.",
    )
    action_param2 = ActionParam(
        name="param",
        type_=int,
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
        type_=str,
        required=True,
        implicit=False,
        description="This is a param.",
    )
    action_param2 = ActionParam(
        name="param",
        type_=int,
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
        inputs=ActionIn(),
        outputs=ActionOut(),
    )
    with pytest.raises(NotImplementedError):
        _ = action.execute(ActionIn())


def test_call_action_setup() -> None:
    """Checks that setup returns self."""
    action = BaseAction(
        pythonic_name="empty_action",
        inputs=ActionIn(),
        outputs=ActionOut(),
    )
    assert action.setup() == action


def test_call_action_setup_and_execute() -> None:
    """Checks that setup returns self and execute raises NotImplementedError."""
    action = BaseAction(
        pythonic_name="empty_action",
        inputs=ActionIn(),
        outputs=ActionOut(),
    )
    with pytest.raises(NotImplementedError):
        assert action.setup().execute(ActionIn([])) == ActionOut([])


def test_action_mismatch_inputs_1() -> None:
    """
    Ensures that the inputs passed to the action correspond
    to the expected inputs.

    Check #1: All the required parameters are there.
    """
    action_param = ActionParam(
        name="a_string",
        type_=str,
        required=True,
        implicit=False,
        description="I'm just a string!",
    )
    action = BaseAction(
        pythonic_name="test_action_simple",
        inputs=ActionIn(action_param),
        outputs=ActionOut(action_param),
    )
    with pytest.raises(
        ActionParamValidationError, match="Missing required parameter"
    ):
        action.inputs.add_inputs(nothing=2)


def test_action_mismatch_inputs_2() -> None:
    """
    Ensures that the inputs passed to the action correspond
    to the expected inputs.

    Check #2: The types of the parameters are correct.
    """
    action_param = ActionParam(
        name="a_string",
        type_=str,
        required=True,
        implicit=False,
        description="I'm just a string!",
    )
    action = BaseAction(
        pythonic_name="test_action_simple",
        inputs=ActionIn(action_param),
        outputs=ActionOut(action_param),
    )
    with pytest.raises(ActionParamValidationError, match="must be of type"):
        action.inputs.add_inputs(a_string=10)


def test_action_mismatch_inputs_3() -> None:
    """
    Ensures that the inputs passed to the action correspond
    to the expected inputs.

    Check #3: Superfluous parameters are not allowed.
    """
    action_param = ActionParam(
        name="a_string",
        type_=str,
        required=True,
        implicit=False,
        description="I'm just a string!",
    )
    action = BaseAction(
        pythonic_name="test_action_simple",
        inputs=ActionIn(action_param),
        outputs=ActionOut(action_param),
    )
    with pytest.raises(ActionParamValidationError, match="Extra parameters"):
        action.inputs.add_inputs(a_string="hi", another="hi again")


def test_action_mismatch_inputs_4() -> None:
    """
    Ensures that the inputs passed to the action correspond
    to the expected inputs.

    Check #4: Positional arguments that override keyword arguments.
    """
    action_param = ActionParam(
        name="a_string",
        type_=str,
        required=True,
        implicit=False,
        description="I'm just a string!",
    )
    action = BaseAction(
        pythonic_name="test_action_simple",
        inputs=ActionIn(action_param),
        outputs=ActionOut(action_param),
    )
    with pytest.raises(ActionParamValidationError, match="defined twice"):
        action.inputs.add_inputs("for_a_string", a_string="hi")


def test_action_mismatch_inputs_5() -> None:
    """
    Ensures that the inputs passed to the action correspond
    to the expected inputs.

    Check #5: Too many positional arguments.
    """
    action_param = ActionParam(
        name="a_string",
        type_=str,
        required=True,
        implicit=False,
        description="I'm just a string!",
    )
    action = BaseAction(
        pythonic_name="test_action_simple",
        inputs=ActionIn(action_param),
        outputs=ActionOut(action_param),
    )
    with pytest.raises(
        ActionParamValidationError, match="Too many positional arguments"
    ):
        action.inputs.add_inputs("a_string", "another_string")


def test_express_action() -> None:
    """Test the make_action function."""

    @make_action
    def test_action(a: int, b: str) -> str:
        return f"{a} {b}"

    logger.debug(test_action(1, "2"))


def test_express_action_from_other_action_class() -> None:
    """Test the make_action function with a custom action class."""

    class CustomAction(BaseAction):
        pythonic_name: str = "custom_action"
        inputs: ActionIn = ActionIn(
            [
                ActionParam(name="a", type_=int),
                ActionParam(name="b", type_=str),
            ]
        )
        outputs: ActionOut = ActionOut([ActionParam(name="result", type_=str)])

    @make_action(from_action=CustomAction)
    def test_action(a: int, b: str) -> str:
        return f"{a} {b}"

    logger.debug(test_action(1, "2"))


def test_express_action_from_other_action_class_with_wrong_input() -> None:
    """Test the make_action function with a custom action class."""

    @make_action(from_action=BaseAction)
    def test_action(a: int, b: str, c: int) -> None:  # pragma: no cover
        _ = (a, b, c)

    with pytest.raises(ActionParamValidationError, match="Missing required"):
        logger.debug(test_action(1, "2"))


def test_express_action_from_other_action_class_with_wrong_output() -> None:
    """Test the make_action function with a custom action class."""

    @make_action(from_action=BaseAction)
    def test_action(a: int, b: str) -> str:
        _ = b
        return a  # type: ignore[return-value] # pyright: ignore[reportReturnType]

    with pytest.raises(
        ActionParamValidationError, match="Parameter result must be of type"
    ):
        logger.debug(test_action(1, "2"))


def test_express_action_from_other_action_class_with_wrong_class() -> None:
    """Test the make_action function with a custom action class."""

    class CustomAction(BaseModel):
        pythonic_name: str = "custom_action"
        inputs: ActionIn = ActionIn(
            [
                ActionParam(name="a", type_=int),
                ActionParam(name="b", type_=str),
            ]
        )
        outputs: ActionOut = ActionOut([ActionParam(name="result", type_=str)])

    with pytest.raises(TypeError, match="must be a subclass of BaseAction"):

        @make_action(from_action=CustomAction)  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
        def test_action(a: int, b: str) -> str:  # pragma: no branch
            return f"{a} {b}"  # pragma: no cover

    with pytest.raises(
        UnboundLocalError, match="cannot access local variable 'test_action'"
    ):
        _ = test_action(1, "2")  # pyright: ignore[reportPossiblyUnboundVariable]
