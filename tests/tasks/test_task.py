"""Test tasks."""
# mypy: disable-error-code="var-annotated"

import sys
from collections import OrderedDict
from typing import Annotated

import pytest

from conatus.actions.preloaded.html_actions import (
    get_attributes_from_list,
    html_find_all,
)
from conatus.actions.preloaded.html_helpers import HTML
from conatus.actions.starter_packs import browsing_actions
from conatus.agents.state import AgentVariable
from conatus.tasks.base import BaseTask, Ps, R, StrictlyTypedBaseTask
from conatus.tasks.default import StrictlyTypedTask, Task
from conatus.utils.errors import EmptyActionListError
from tests.utils import fixtures_folder

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


@pytest.fixture
def html_document() -> HTML:
    """Return an HTML document."""
    return HTML.from_file(str(fixtures_folder / "le_monde.html"))


def test_base_task_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        _ = BaseTask(description="")  # type: ignore[abstract] # pyright: ignore[reportAbstractUsage, reportUnknownVariableType]


def test_strictly_typed_task_can_be_instantiated() -> None:
    with pytest.raises(TypeError):
        _ = StrictlyTypedBaseTask(description="")  # type: ignore[abstract] # pyright: ignore[reportAbstractUsage, reportUnknownVariableType]


def test_task_can_be_instantiated() -> None:
    task = Task(description="")  # type: ignore[var-annotated] # pyright: ignore[reportUnknownVariableType]
    assert not task.description
    assert not task.task_info.user_prompt


def test_task_description_is_immutable() -> None:
    task = Task(description="")  # type: ignore[var-annotated] # pyright: ignore[reportUnknownVariableType]
    with pytest.raises(AttributeError):
        task.description = "new description"  # type: ignore[misc] # pyright: ignore[reportAttributeAccessIssue]


def test_task_handle_inputs() -> None:
    task = Task(
        description="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs={"htmldoc": HTML},
        outputs=Annotated[list[str], "links"],
    )
    assert task.task_info.inputs_are_predefined is False
    assert task.task_info.predefined_inputs is None
    assert task.inputs == OrderedDict({"htmldoc": HTML})
    assert task.task_info.inputs_form == "dict"
    assert task.task_info.outputs_form == "singleton"


def test_task_handle_tuple_outputs() -> None:
    task = Task(
        description=(
            "I give you a natural language calculation."
            " Give me the calculator query, and the result."
        ),
        inputs=str,
        outputs=tuple[str, float],
    )
    assert task.task_info.inputs_are_predefined is False
    assert task.task_info.predefined_inputs is None
    assert task.task_info.inputs_form == "singleton"
    assert task.task_info.outputs_form == "singleton"
    assert task.task_info.inputs == OrderedDict({"str_0": str})
    assert task.task_info.outputs == OrderedDict(
        {"output_tuple_0": tuple[str, float]}
    )


def test_task_handle_list_outputs() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description=(
            "I give you a natural language calculation."
            " Give me the calculator query, and the result."
        ),
        inputs=str,
        outputs=[str, float],
    )
    assert task.task_info.inputs == OrderedDict({"str_0": str})
    assert task.task_info.outputs == OrderedDict(
        {"output_str_0": str, "output_float_0": float}
    )


def test_task_handle_inputs_as_list() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs=[HTML],
        outputs=[list[str]],
    )
    assert task.task_info.inputs_are_predefined is False
    assert task.task_info.predefined_inputs is None
    assert task.inputs == OrderedDict({"html_0": HTML})
    assert task.task_info.inputs_form == "list"
    assert task.outputs == OrderedDict({"output_list_0": list[str]})
    assert task.task_info.outputs_form == "list"


def test_task_handle_inputs_as_singleton() -> None:
    task = Task(
        description="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs=HTML,
        outputs=list[str],
    )
    assert task.task_info.inputs_are_predefined is False
    assert task.task_info.predefined_inputs is None
    assert task.inputs == OrderedDict({"html_0": HTML})
    assert task.inputs_form == "singleton"
    assert task.outputs == OrderedDict({"output_list_0": list[str]})
    assert task.outputs_form == "singleton"


def test_task_setting_inputs_type_fails() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs={"htmldoc": HTML},
    )
    with pytest.raises(
        AttributeError,
        match=(
            r"You cannot change the inputs form\. "
            r"Please use the constructor instead\."
        ),
    ):
        task.inputs_form = "list"


def test_task_actions_provided_are_handled() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs={"htmldoc": HTML},
    )
    assert task.task_info.user_provided_actions == OrderedDict(
        [
            ("html_find_all", html_find_all),
            ("get_attributes_from_list", get_attributes_from_list),
        ]
    )
    assert "terminate_" in task.task_info.task_provided_actions


def test_task_set_inputs_fail() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
    )
    with pytest.raises(
        AttributeError,
        match=(
            r"You cannot change the inputs\. "
            r"Please use the constructor instead\."
        ),
    ):
        task.inputs = {"htmldoc": HTML}  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]


def test_task_setting_outputs_type_fails() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        outputs={"links": list[str]},
    )
    with pytest.raises(
        AttributeError,
        match=(
            r"You cannot change the outputs form\. "
            r"Please use the constructor instead\."
        ),
    ):
        task.outputs_form = "list"


def test_task_fails_inputs_and_starting_variables(html_document: HTML) -> None:
    with pytest.raises(
        ValueError, match="You provided both 'inputs' and 'starting_variables'"
    ):
        _ = Task(  # pyright: ignore[reportUnknownVariableType]
            description="Get all the links from the page",
            actions=[html_find_all, get_attributes_from_list],
            starting_variables=[html_document],
            inputs={"html_0": HTML},
        )


class StrictTask(BaseTask[R, Ps]):
    accepts_empty_actions_parameter: bool = False

    @override
    def run(self, *args: Ps.args, **kwargs: Ps.kwargs) -> None:  # type: ignore[override]
        pass  # pragma: no cover


def test_agent_handle_empty_action_list() -> None:
    with pytest.raises(EmptyActionListError):
        _ = StrictTask(  # pyright: ignore[reportUnknownVariableType]
            description="Get all the links from the page",
        )


def test_task_puts_standard_actions_in_task() -> None:
    links_task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
    )
    assert len(links_task.actions) > 0


def test_task_with_starting_variables() -> None:
    links_task = Task(
        description="Get all the links from the page",
        starting_variables={"html_doc": html_document},
        outputs=list[str],
    )
    assert len(links_task.actions) > 0
    assert links_task.task_info.predefined_inputs is not None
    assert links_task.task_info.inputs_are_predefined is True
    assert links_task.task_info.predefined_inputs == OrderedDict(
        [
            (
                "html_doc",
                AgentVariable(
                    name="html_doc",
                    var=html_document,
                    imported=True,
                ),
            )
        ]
    )
    assert links_task.starting_variables == OrderedDict(
        [
            (
                "html_doc",
                AgentVariable(
                    name="html_doc",
                    var=html_document,
                    imported=True,
                ),
            )
        ]
    )


def test_task_with_additional_actions() -> None:
    class BrowserTask(Task[R, Ps]):
        additional_actions = [browsing_actions]  # type: ignore[assignment] # pyright: ignore[reportAssignmentType, reportUnannotatedClassAttribute] # noqa: RUF012

    browser_task = BrowserTask(
        description="Get all the links from the page",
        outputs=list[str],
    )
    three = 3
    assert len(browser_task.actions) > three
    assert len(browser_task.task_info.user_provided_actions_keys) == 0


def test_task_with_additional_actions_but_is_callable() -> None:
    def simple_callable() -> None:
        pass  # pragma: no cover

    class SimpleCallableTask(Task[R, Ps]):
        additional_actions = [simple_callable]  # type: ignore[assignment] # pyright: ignore[reportAssignmentType, reportUnannotatedClassAttribute] # noqa: RUF012

    simple_task = SimpleCallableTask(
        description="Don't do anything",
        outputs=list[str],
    )
    one = 1
    assert len(simple_task.actions) > one
    assert simple_task.task_info.user_provided_actions_keys == []
    assert (
        "test_task_with_additional_actions_but_is_callable-"
        "<locals>-simple_callable"
    ) in simple_task.task_info.task_provided_actions


def test_task_set_actions_property_fails() -> None:
    task = Task(description="")  # pyright: ignore[reportUnknownVariableType]
    task.running = True
    with pytest.raises(AttributeError):
        task.actions = [html_find_all]


def test_task_set_actions_property_succeeds() -> None:
    task = Task(description="")  # pyright: ignore[reportUnknownVariableType]
    task.actions = [html_find_all]
    assert len(task.task_info.user_provided_actions_keys) == 1


def test_task_set_outputs_property_fails() -> None:
    task = Task(description="")  # pyright: ignore[reportUnknownVariableType]
    task.running = True
    with pytest.raises(AttributeError):
        task.outputs = {"links": list[str]}  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]


def test_task_set_outputs_property_succeeds() -> None:
    task = Task(description="")  # pyright: ignore[reportUnknownVariableType]
    task.outputs = {"links": list[str]}  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]
    assert task.outputs == OrderedDict({"links": list[str]})


def test_strictly_typed_task_is_same_as_task() -> None:
    task = StrictlyTypedTask(description="")  # pyright: ignore[reportUnknownVariableType]
    assert task.task_info == Task(description="").task_info
