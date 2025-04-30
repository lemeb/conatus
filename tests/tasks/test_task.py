"""Test tasks."""
# mypy: disable-error-code="var-annotated"

import sys
from collections import OrderedDict
from typing import Annotated

import pytest

from conatus._types import RawAction
from conatus.actions.preloaded.html_actions import (
    get_attributes_from_list,
    html_find_all,
)
from conatus.actions.preloaded.html_helpers import HTML
from conatus.actions.starter_packs import browsing_actions
from conatus.agents.base import Agent, MockAgent
from conatus.models.inputs_outputs.response import MockAIResponse
from conatus.runtime.variable import RuntimeVariable
from conatus.tasks.base import BaseTask, Ps, R
from conatus.tasks.decorator import task
from conatus.tasks.default import StrictlyTypedTask, Task
from conatus.utils.callable_parsing.parse_inputs import (
    extract_starting_variables,
)
from conatus.utils.callable_parsing.parse_outputs import convert_to_output_form
from conatus.utils.errors import EmptyActionListError, WrongArgsToAgentRunError
from tests.utils import fixtures_folder

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


@pytest.fixture
def html_document() -> HTML:
    """Return an HTML document."""
    return HTML.from_file(str(fixtures_folder / "le_monde.html"))


def test_task_can_be_instantiated() -> None:
    task = Task("", name="")  # type: ignore[var-annotated] # pyright: ignore[reportUnknownVariableType]
    assert not task.description
    assert not task.definition.user_prompt


def test_task_description_is_immutable() -> None:
    task = Task("", name="")  # type: ignore[var-annotated] # pyright: ignore[reportUnknownVariableType]
    with pytest.raises(AttributeError):
        task.description = "new description"  # type: ignore[misc] # pyright: ignore[reportAttributeAccessIssue]


def test_task_handle_inputs() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
        name="",
        actions=[html_find_all, get_attributes_from_list],
        inputs={"htmldoc": HTML},
        outputs=Annotated[list[str], "links"],
    )
    assert task.definition.inputs_are_predefined is False
    assert task.definition.predefined_inputs is None
    assert task.inputs == OrderedDict({"htmldoc": HTML})
    assert task.definition.inputs_form == "dict"
    assert task.definition.outputs_form == "singleton"


def test_task_handle_tuple_outputs() -> None:
    task = Task(
        description=(
            "I give you a natural language calculation."
            " Give me the calculator query, and the result."
        ),
        name="",
        inputs=str,
        outputs=tuple[str, float],
    )
    assert task.definition.inputs_are_predefined is False
    assert task.definition.predefined_inputs is None
    assert task.definition.inputs_form == "singleton"
    assert task.definition.outputs_form == "singleton"
    assert task.definition.inputs == OrderedDict({"str_0": str})
    assert task.definition.outputs == OrderedDict({"result": tuple[str, float]})
    assert convert_to_output_form(
        task.definition,
        {
            "result": RuntimeVariable(
                name="result",
                value=("2+2", 4.0),
                imported=True,
            )
        },
    ) == ("2+2", 4.0)


def test_task_handle_list_outputs() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description=(
            "I give you a natural language calculation."
            " Give me the calculator query, and the result."
        ),
        name="",
        inputs=str,
        outputs=[str, float],
    )
    assert task.definition.inputs == OrderedDict({"str_0": str})
    assert task.definition.outputs == OrderedDict(
        {"output_str_0": str, "output_float_0": float}
    )
    assert convert_to_output_form(
        task.definition,
        {
            "output_str_0": RuntimeVariable(
                name="output_str_0",
                value="2+2",
                imported=True,
            ),
            "output_float_0": RuntimeVariable(
                name="output_float_0",
                value=4.0,
                imported=True,
            ),
        },
    ) == ("2+2", 4.0)


def test_task_handle_none_outputs() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
        name="",
    )
    assert (
        convert_to_output_form(
            task.definition,
            {},
        )
        is None
    )


def test_task_handle_inputs_as_list() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
        name="",
        actions=[html_find_all, get_attributes_from_list],
        inputs=[HTML],
        outputs=[list[str]],
    )
    assert task.definition.inputs_are_predefined is False
    assert task.definition.predefined_inputs is None
    assert task.inputs == OrderedDict({"html_0": HTML})
    assert task.definition.inputs_form == "list"
    assert task.outputs == OrderedDict({"result": list[str]})
    assert task.definition.outputs_form == "list"


def test_task_handle_inputs_as_singleton() -> None:
    task = Task(
        description="Get all the links from the page",
        name="",
        actions=[html_find_all, get_attributes_from_list],
        inputs=HTML,
        outputs=list[str],
    )
    assert task.definition.inputs_are_predefined is False
    assert task.definition.predefined_inputs is None
    assert task.inputs == OrderedDict({"html_0": HTML})
    assert task.inputs_form == "singleton"
    assert task.outputs == OrderedDict({"result": list[str]})
    assert task.outputs_form == "singleton"


def test_task_setting_inputs_type_fails() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
        name="",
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
        name="",
        actions=[html_find_all, get_attributes_from_list],
        inputs={"htmldoc": HTML},
    )
    assert task.definition.user_provided_actions == OrderedDict(
        [
            ("html_find_all", html_find_all),
            ("get_attributes_from_list", get_attributes_from_list),
        ]
    )
    assert "terminate" in task.definition.task_provided_actions


def test_task_set_inputs_fail() -> None:
    task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
        name="",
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
        name="",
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
            name="",
            actions=[html_find_all, get_attributes_from_list],
            starting_variables=[html_document],
            inputs={"html_0": HTML},
        )


class StrictTask(BaseTask[R, Ps]):
    accepts_empty_actions_parameter: bool = False

    def _run(
        self,
        *args: Ps.args,  # pyright: ignore[reportUnusedParameter]
        **kwargs: Ps.kwargs,  # pyright: ignore[reportUnusedParameter]
    ) -> None:
        pass  # pragma: no cover


def test_agent_handle_empty_action_list() -> None:
    with pytest.raises(EmptyActionListError):
        _ = StrictTask(  # pyright: ignore[reportUnknownVariableType]
            description="Get all the links from the page",
            name="",
        )


def test_task_without_agent_cls_fails() -> None:
    with pytest.raises(
        AttributeError,
        match="'StrictTask' object has no attribute 'agent_cls'",
    ):
        _ = StrictTask(  # pyright: ignore[reportUnknownVariableType]
            description="Get all the links from the page",
            name="",
            actions=[html_find_all, get_attributes_from_list],
        )


def test_task_puts_standard_actions_in_task() -> None:
    links_task = Task(  # pyright: ignore[reportUnknownVariableType]
        description="Get all the links from the page",
        name="",
    )
    assert len(links_task.actions) > 0


def test_task_with_starting_variables() -> None:
    links_task = Task(
        description="Get all the links from the page",
        name="",
        starting_variables={"html_doc": html_document},
        outputs=list[str],
    )
    assert len(links_task.actions) > 0
    assert links_task.definition.predefined_inputs is not None
    assert links_task.definition.inputs_are_predefined is True
    assert links_task.definition.predefined_inputs == OrderedDict(
        [
            (
                "html_doc",
                RuntimeVariable(
                    name="html_doc",
                    value=html_document,
                    imported=True,
                ),
            )
        ]
    )
    assert links_task.starting_variables == OrderedDict(
        [
            (
                "html_doc",
                RuntimeVariable(
                    name="html_doc",
                    value=html_document,
                    imported=True,
                ),
            )
        ]
    )


def test_task_with_additional_actions() -> None:
    class BrowserTask(Task[R, Ps]):
        @override
        def additional_actions(self) -> list[RawAction]:
            _ = self
            return [browsing_actions]

    browser_task = BrowserTask(
        description="Get all the links from the page",
        name="",
        outputs=list[str],
    )
    three = 3
    assert len(browser_task.actions) > three
    assert len(browser_task.definition.user_provided_actions_keys) == 0


def test_task_with_additional_actions_but_is_callable() -> None:
    def simple_callable() -> None:
        pass  # pragma: no cover

    class SimpleCallableTask(Task[R, Ps]):
        @override
        def additional_actions(self) -> list[RawAction]:
            _ = self
            return [simple_callable]

    simple_task = SimpleCallableTask(
        description="Don't do anything",
        name="",
        outputs=list[str],
    )
    one = 1
    assert len(simple_task.actions) > one
    assert simple_task.definition.user_provided_actions_keys == []
    assert (
        "test_task_with_additional_actions_but_is_callable-"
        "<locals>-simple_callable"
    ) in simple_task.definition.task_provided_actions


def test_task_set_actions_property_fails() -> None:
    task = Task(description="", name="")  # pyright: ignore[reportUnknownVariableType]
    task.running = True
    with pytest.raises(AttributeError):
        task.actions = [html_find_all]


def test_task_set_actions_property_succeeds() -> None:
    task = Task(description="", name="")  # pyright: ignore[reportUnknownVariableType]
    task.actions = [html_find_all]
    assert len(task.definition.user_provided_actions_keys) == 1


def test_task_set_outputs_property_fails() -> None:
    task = Task(description="", name="")  # pyright: ignore[reportUnknownVariableType]
    task.running = True
    with pytest.raises(AttributeError):
        task.outputs = {"links": list[str]}  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]


def test_task_set_outputs_property_succeeds() -> None:
    task = Task(description="", name="")  # pyright: ignore[reportUnknownVariableType]
    task.outputs = {"links": list[str]}  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]
    assert task.outputs == OrderedDict({"links": list[str]})


def test_strictly_typed_task_is_same_as_task() -> None:
    task = StrictlyTypedTask(description="", name="")  # pyright: ignore[reportUnknownVariableType]
    for attr in task.definition.__dict__:
        if attr == "actions":
            continue
        assert getattr(task.definition, attr) == getattr(
            Task(description="", name="").definition, attr
        )


def test_task_with_specific_agent_cls() -> None:
    task = Task(description="", name="", agent_cls=Agent)  # pyright: ignore[reportUnknownVariableType]
    assert task.agent_cls is Agent  # pyright: ignore[reportUnknownMemberType]


def test_task_agent_cls_not_instance() -> None:
    task_0 = Task(description="", name="")  # pyright: ignore[reportUnknownVariableType]
    agent = task_0.agent  # pyright: ignore[reportUnknownMemberType, reportUnknownVariableType]
    with pytest.raises(
        TypeError,
        match="The 'agent_cls' parameter must be a class, not an instance",
    ):
        _ = Task(description="", name="", agent_cls=agent)  # type: ignore[call-overload]  # pyright: ignore[reportUnknownVariableType, reportArgumentType, reportCallIssue]


@pytest.fixture
def task_with_no_inputs() -> Task[list[str], []]:
    return Task(description="", name="", outputs=list[str])


@pytest.fixture
def task_with_singleton_inputs() -> Task[list[str], [HTML]]:
    return Task(description="", name="", inputs=HTML, outputs=list[str])


@pytest.fixture
def task_with_list_inputs() -> Task[list[str], [HTML, str]]:
    return Task(description="", name="", inputs=[HTML, str], outputs=list[str])


@pytest.fixture
def task_with_dict_inputs() -> Task[list[str], [HTML, str]]:
    return Task(
        description="",
        name="",
        inputs={"html_doc": HTML, "str_doc": str},
        outputs=list[str],
    )


@pytest.fixture
def task_with_predefined_singleton_inputs(
    html_document: HTML,
) -> Task[list[str], [HTML]]:
    return Task(
        description="",
        name="",
        outputs=list[str],
        starting_variables={"html_doc": html_document},
    )


@pytest.fixture
def task_with_predefined_list_inputs(
    html_document: HTML,
) -> Task[list[str], [HTML, str]]:
    return Task(
        description="",
        name="",
        outputs=list[str],
        starting_variables=[html_document, "hello"],
    )


@pytest.fixture
def task_with_predefined_dict_inputs(
    html_document: HTML,
) -> Task[list[str], [HTML, str]]:
    return Task(
        description="",
        name="",
        outputs=list[str],
        starting_variables={"html_doc": html_document, "str_doc": "hello"},
    )


def test_task_with_no_inputs(task_with_no_inputs: Task[list[str], []]) -> None:
    assert task_with_no_inputs.definition.inputs_form == "none"
    assert task_with_no_inputs.definition.inputs == OrderedDict()


def test_task_with_no_inputs_succeeds_with_no_input(
    task_with_no_inputs: Task[list[str], []],
) -> None:
    assert (
        extract_starting_variables(
            task_with_no_inputs.definition,
            task_with_no_inputs.config,
        )
        == OrderedDict()
    )


def test_task_with_no_inputs_fails_with_singleton(
    task_with_no_inputs: Task[list[str], []],
    html_document: HTML,
) -> None:
    with pytest.raises(
        WrongArgsToAgentRunError,
        match="You provided inputs, but the agent does not expect",
    ):
        _ = extract_starting_variables(
            task_with_no_inputs.definition,
            task_with_no_inputs.config,
            html_document,
        )


def test_task_with_no_inputs_fails_with_list(
    task_with_no_inputs: Task[list[str], []],
    html_document: HTML,
) -> None:
    with pytest.raises(
        WrongArgsToAgentRunError,
        match="You provided inputs, but the agent does not expect",
    ):
        _ = extract_starting_variables(
            task_with_no_inputs.definition,
            task_with_no_inputs.config,
            html_document,
            html_document,
        )


def test_task_with_no_inputs_fails_with_dict(
    task_with_no_inputs: Task[list[str], []],
    html_document: HTML,
) -> None:
    with pytest.raises(
        WrongArgsToAgentRunError,
        match="You provided inputs, but the agent does not expect",
    ):
        _ = extract_starting_variables(
            task_with_no_inputs.definition,
            task_with_no_inputs.config,
            html_doc=html_document,
            str_doc="hello",
        )


def test_task_with_singleton_inputs(
    task_with_singleton_inputs: Task[list[str], [HTML]],
) -> None:
    assert task_with_singleton_inputs.definition.inputs_form == "singleton"
    assert task_with_singleton_inputs.definition.inputs == OrderedDict(
        {"html_0": HTML}
    )


def test_task_with_list_inputs(
    task_with_list_inputs: Task[list[str], [HTML, str]],
) -> None:
    assert task_with_list_inputs.definition.inputs_form == "list"
    assert task_with_list_inputs.definition.inputs == OrderedDict(
        {"html_0": HTML, "str_0": str}
    )


def test_task_with_dict_inputs(
    task_with_dict_inputs: Task[list[str], [HTML, str]],
) -> None:
    assert task_with_dict_inputs.definition.inputs_form == "dict"
    assert task_with_dict_inputs.definition.inputs == OrderedDict(
        {"html_doc": HTML, "str_doc": str}
    )


def test_extract_starting_variable_singleton(
    task_with_singleton_inputs: Task[list[str], [HTML]],
    html_document: HTML,
) -> None:
    assert extract_starting_variables(
        task_with_singleton_inputs.definition,
        task_with_singleton_inputs.config,
        html_document,
    ) == OrderedDict(
        {
            "html_0": RuntimeVariable(
                name="html_0", value=html_document, imported=True
            )
        }
    )


def test_extract_starting_variable_singleton_fails_with_no_input(
    task_with_singleton_inputs: Task[list[str], [HTML]],
) -> None:
    with pytest.raises(
        WrongArgsToAgentRunError,
        match="You provided no inputs, but the agent expects one",
    ):
        _ = extract_starting_variables(
            task_with_singleton_inputs.definition,
            task_with_singleton_inputs.config,
        )


def test_extract_starting_variable_singleton_fails_with_list(
    task_with_singleton_inputs: Task[list[str], [HTML]],
    html_document: HTML,
) -> None:
    with pytest.raises(
        WrongArgsToAgentRunError,
        match="You provided more than one input, but the agent",
    ):
        _ = extract_starting_variables(
            task_with_singleton_inputs.definition,
            task_with_singleton_inputs.config,
            html_document,
            html_document,
        )


def test_extract_starting_variable_singleton_fails_with_kwarg(
    task_with_singleton_inputs: Task[list[str], [HTML]],
    html_document: HTML,
) -> None:
    with pytest.raises(
        WrongArgsToAgentRunError,
        match="Your agent expects one input, whose auto-generated name",
    ):
        _ = extract_starting_variables(
            task_with_singleton_inputs.definition,
            task_with_singleton_inputs.config,
            html_doc=html_document,
        )


def test_extract_starting_variable_singleton_works_with_kwarg_with_right_name(
    task_with_singleton_inputs: Task[list[str], [HTML]],
    html_document: HTML,
) -> None:
    assert extract_starting_variables(
        task_with_singleton_inputs.definition,
        task_with_singleton_inputs.config,
        html_0=html_document,
    ) == OrderedDict(
        {
            "html_0": RuntimeVariable(
                name="html_0", value=html_document, imported=True
            )
        }
    )


def test_extract_starting_variable_list(
    task_with_list_inputs: Task[list[str], [HTML, str]],
    html_document: HTML,
) -> None:
    assert extract_starting_variables(
        task_with_list_inputs.definition,
        task_with_list_inputs.config,
        html_document,
        "hello",
    ) == OrderedDict(
        {
            "html_0": RuntimeVariable(
                name="html_0", value=html_document, imported=True
            ),
            "str_0": RuntimeVariable(
                name="str_0", value="hello", imported=True
            ),
        }
    )


def test_extract_starting_variable_list_fails_with_dict(
    task_with_list_inputs: Task[list[str], [HTML, str]],
    html_document: HTML,
) -> None:
    with pytest.raises(
        WrongArgsToAgentRunError,
        match=(
            "You provided keyword arguments, but the agent expects"
            " a list of inputs"
        ),
    ):
        _ = extract_starting_variables(
            task_with_list_inputs.definition,
            task_with_list_inputs.config,
            html_doc=html_document,
            str_doc="hello",
        )


def test_extract_starting_variable_dict_fails_with_list(
    task_with_dict_inputs: Task[list[str], [HTML, str]],
    html_document: HTML,
) -> None:
    with pytest.raises(
        WrongArgsToAgentRunError,
        match="The inputs you provided do not match the expected inputs",
    ):
        _ = extract_starting_variables(
            task_with_dict_inputs.definition,
            task_with_dict_inputs.config,
            html_document,
            "hello",
        )


def test_extract_starting_variable_dict(
    task_with_dict_inputs: Task[list[str], [HTML, str]],
    html_document: HTML,
) -> None:
    assert extract_starting_variables(
        task_with_dict_inputs.definition,
        task_with_dict_inputs.config,
        html_doc=html_document,
        str_doc="hello",
    ) == OrderedDict(
        {
            "html_doc": RuntimeVariable(
                name="html_doc", value=html_document, imported=True
            ),
            "str_doc": RuntimeVariable(
                name="str_doc", value="hello", imported=True
            ),
        }
    )


def test_task_with_predefined_singleton_inputs_fails_with_list(
    task_with_predefined_singleton_inputs: Task[list[str], [HTML]],
    html_document: HTML,
) -> None:
    with pytest.raises(
        WrongArgsToAgentRunError,
        match="The inputs you provided do not match the expected inputs",
    ):
        _ = extract_starting_variables(
            task_with_predefined_singleton_inputs.definition,
            task_with_predefined_singleton_inputs.config,
            html_doc=html_document,
            str_doc="hello",
        )


def test_default_task_can_be_init_with_mock_agent_and_run() -> None:
    task = Task(
        description="Give me the URL to the connecticut state legislature",
        name="",
        outputs=str,
        agent_cls=MockAgent,
        mock_responses=[
            MockAIResponse(
                tool_calls=[("terminate", {"success": True, "result": "1"})],
            ),
        ],
    )
    assert task.run() == "1"


def test_default_task_can_be_init_with_mock_agent_and_called() -> None:
    task = Task(
        description="Give me the URL to the connecticut state legislature",
        name="",
        outputs=str,
        agent_cls=MockAgent,
        mock_responses=[
            MockAIResponse(
                text="```python\nterminate(success=True, result='1')\n```",
            ),
        ],
    )
    assert task() == "1"


def test_predefined_list_inputs_fixture(
    task_with_predefined_list_inputs: Task[list[str], [HTML, str]],
    html_document: "HTML",
) -> None:
    """Test that predefined list inputs are set correctly."""
    predefined = task_with_predefined_list_inputs.definition.predefined_inputs
    assert predefined is not None
    expected = OrderedDict(
        [
            (
                "html_0",
                RuntimeVariable(
                    name="html_0", value=html_document, imported=True
                ),
            ),
            (
                "str_0",
                RuntimeVariable(name="str_0", value="hello", imported=True),
            ),
        ]
    )
    assert predefined == expected


def test_predefined_list_inputs_fail_with_extra_args(
    task_with_predefined_list_inputs: Task[list[str], [HTML, str]],
    html_document: HTML,
) -> None:
    """Test that passing extra inputs to a predefined list task fails."""
    with pytest.raises(
        WrongArgsToAgentRunError,
        match=(
            "The number of inputs you provided does not match the "
            "expected number of inputs"
        ),
    ):
        _ = extract_starting_variables(
            task_with_predefined_list_inputs.definition,
            task_with_predefined_list_inputs.config,
            html_document,
            "hello",
            2020,
        )


def test_predefined_dict_inputs_fixture(
    task_with_predefined_dict_inputs: Task[list[str], [HTML, str]],
    html_document: HTML,
) -> None:
    """Test that predefined dict inputs are set correctly."""
    predefined = task_with_predefined_dict_inputs.definition.predefined_inputs
    assert predefined is not None
    expected = OrderedDict(
        [
            (
                "html_doc",
                RuntimeVariable(
                    name="html_doc", value=html_document, imported=True
                ),
            ),
            (
                "str_doc",
                RuntimeVariable(name="str_doc", value="hello", imported=True),
            ),
        ]
    )
    assert predefined == expected


def test_task_can_be_used_as_decorator() -> None:
    @Task
    def my_task(html_doc: HTML) -> str:  # type: ignore[empty-body]  # pyright: ignore[reportUnusedParameter]
        ...

    @Task(actions=[html_find_all])
    def my_task_with_actions(html_doc: HTML) -> str:  # type: ignore[empty-body]  # pyright: ignore[reportUnusedParameter]
        ...

    @Task(config={"preferred_model": "openai:gpt-4o"})
    def my_task_with_inputs(html_doc: HTML) -> str:  # type: ignore[empty-body]  # pyright: ignore[reportUnusedParameter]
        ...

    @task
    def my_task_decorated(html_doc: HTML) -> str:  # type: ignore[empty-body]  # pyright: ignore[reportUnusedParameter]
        ...

    assert my_task.__class__ == Task
    assert my_task_with_actions.__class__ == Task
    assert my_task_with_inputs.__class__ == Task
    assert my_task_decorated.__class__ == Task


def test_task_invalid_decorator_name() -> None:
    with pytest.raises(
        ValueError,
        match=(
            r"You must pass a name and a description for the task."
            r"By the way, you might find useful to use the `@Task` decorator."
        ),
    ):

        @Task(description="")  # type: ignore[call-overload, misc] # pyright: ignore[reportArgumentType]
        def my_task(html_doc: HTML) -> str:  # type: ignore[empty-body]  # pyright: ignore[reportUnusedParameter, reportUnusedFunction]
            ...


def test_task_invalid_decorator_arguments() -> None:
    with pytest.raises(
        ValueError,
        match=(
            r"You cannot provide any of the following arguments "
            r"when using the `@Task` decorator: `inputs`, `outputs`, "
            r"`starting_variables`."
        ),
    ):

        @Task(inputs=str)  # type: ignore[call-overload, misc] # pyright: ignore[reportArgumentType]
        def my_task(html_doc: HTML) -> str:  # type: ignore[empty-body]  # pyright: ignore[reportUnusedParameter, reportUnusedFunction]
            ...


def test_task_invalid_positional_and_description_arguments() -> None:
    with pytest.raises(
        ValueError,
        match=(
            r"You cannot pass a description as a positional argument "
            r"and as a keyword argument at the same time."
        ),
    ):
        _ = Task("", description="", name="", inputs=str)  # type: ignore[call-overload] # pyright: ignore[reportCallIssue, reportArgumentType, reportUnknownVariableType]


def test_task_decorator_cannot_take_a_fn_and_inputs_or_outputs() -> None:
    def my_fn() -> None:
        pass

    with pytest.raises(
        ValueError,
        match=(
            "You cannot provide either `inputs` "
            "or `outputs` to the `@Task` decorator"
        ),
    ):
        _ = Task(my_fn, inputs=str)  # type: ignore[call-overload] # pyright: ignore[reportArgumentType]

    with pytest.raises(
        ValueError,
        match=(
            "You cannot provide either `inputs` "
            "or `outputs` to the `@Task` decorator"
        ),
    ):
        _ = Task(my_fn, outputs=str)  # type: ignore[call-overload] # pyright: ignore[reportArgumentType]


def test_can_subclass_task() -> None:
    class MyTask(Task[R, Ps]): ...

    assert issubclass(MyTask, Task)

    @MyTask
    def my_task(html_doc: HTML) -> str:  # type: ignore[empty-body]  # pyright: ignore[reportUnusedParameter]
        ...

    assert my_task.__class__ == MyTask
