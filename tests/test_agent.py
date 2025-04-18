"""Test the `Agent` class."""
# pyright: reportPrivateUsage=false

import logging
import os
import sys
from collections import OrderedDict
from typing import Any, final

import pandas as pd
import pytest

from conatus import action
from conatus.actions.action import Action, TypedAction
from conatus.actions.preloaded.html_actions import (
    get_attributes_from_list,
    html_find_all,
)
from conatus.actions.preloaded.html_helpers import HTML
from conatus.agents import Agent
from conatus.agents.default import StrictlyTypedAgent
from conatus.models.open_ai import OpenAIModel
from conatus.runtime.variable import (
    LLMImageReprProvider,
    LLMReprProvider,
    RuntimeVariable,
    llm_repr,
)
from conatus.utils.errors import (
    AIModelAPIKeyMissingError,
    EmptyActionListError,
    InvalidStepNumberError,
    NoAvailableActionsError,
    WrongArgsToAgentRunError,
)
from tests.fixtures.raw_functions import ActionTest3

from .utils import fixtures_folder

if sys.version_info >= (3, 12):
    from typing import override
else:  # pragma: no cover
    from typing_extensions import override  # pyright: ignore[reportUnreachable]


@pytest.fixture
def html_document() -> HTML:
    """Return an HTML document."""
    return HTML.from_file(str(fixtures_folder / "le_monde.html"))


def simple_callable(  # type: ignore[empty-body] # pragma: no cover
    arg0: int,  # pyright: ignore[reportUnusedParameter]
    arg1: str,  # pyright: ignore[reportUnusedParameter]
) -> tuple[int, str]: ...


def test_agent_fails_without_openai_key(html_document: HTML) -> None:
    # unset the OPENAI_API_KEY environment variable

    _ = str(os.environ.pop("OPENAI_API_KEY", "none"))
    _ = os.environ.pop("ALWAYS_USE_MOCK", "none")
    os.environ["TEST_DO_NOT_LOAD_DOTENV"] = "true"
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all],
        starting_variables=[html_document],
    )
    with pytest.raises(AIModelAPIKeyMissingError):
        _ = agent._initialize_run()

    os.environ["OPENAI_API_KEY"] = "fake"
    del os.environ["TEST_DO_NOT_LOAD_DOTENV"]


def test_agent_handle_starting_variables(html_document: HTML) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
    )
    _ = agent._initialize_run()
    expected_variables = OrderedDict(
        {
            "html_0": RuntimeVariable(
                name="html_0", value=html_document, imported=True
            )
        }
    )
    assert agent.variables == expected_variables
    assert agent.task.inputs_are_predefined is True
    assert agent.task.predefined_inputs == expected_variables
    assert agent.starting_variables == expected_variables


def test_agent_handle_no_specified_return(html_document: HTML) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
    )
    _ = agent._initialize_run()
    assert agent.actions[-1].name == "terminate"
    terminate_params = agent.actions[-1]._function_info.parameters
    assert set(terminate_params.keys()) == {"success", "result"}
    assert terminate_params["success"].type_hint is bool
    assert terminate_params["success"].is_required is True
    assert terminate_params["success"].is_json_serializable is True
    assert terminate_params["success"].default_value == ...
    assert terminate_params["result"].type_hint is Any
    assert terminate_params["result"].is_required is True
    assert terminate_params["result"].is_json_serializable is True
    assert terminate_params["result"].default_value == ...


def test_agent_handle_inputs() -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs={"htmldoc": HTML},
        outputs={"links": list[str]},
    )
    assert agent.task.inputs_are_predefined is False
    assert agent.task.predefined_inputs is None
    assert agent.inputs == OrderedDict({"htmldoc": HTML})
    assert agent.inputs_type == "dict"
    assert agent.outputs == OrderedDict({"links": list[str]})
    assert agent.outputs_type == "dict"


def test_agent_handle_inputs_as_list() -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs=[HTML],
        outputs=[list[str]],
    )
    assert agent.task.inputs_are_predefined is False
    assert agent.task.predefined_inputs is None
    assert agent.inputs == OrderedDict({"html_0": HTML})
    assert agent.inputs_type == "list"
    assert agent.outputs == OrderedDict({"result": list[str]})
    assert agent.outputs_type == "list"


def test_agent_handle_inputs_as_singleton() -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs=HTML,
        outputs=list[str],
    )
    assert agent.task.inputs_are_predefined is False
    assert agent.task.predefined_inputs is None
    assert agent.inputs == OrderedDict({"html_0": HTML})
    assert agent.inputs_type == "singleton"
    assert agent.outputs == OrderedDict({"result": list[str]})
    assert agent.outputs_type == "singleton"


def test_agent_setting_inputs_type_fails() -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs={"htmldoc": HTML},
    )
    with pytest.raises(
        AttributeError,
        match=(
            r"You cannot change the inputs type\. "
            r"Please use the constructor instead\."
        ),
    ):
        agent.inputs_type = "list"


def test_agent_set_inputs_fail() -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
    )
    with pytest.raises(
        AttributeError,
        match=(
            r"You cannot change the inputs\. "
            r"Please use the constructor instead\."
        ),
    ):
        agent.inputs = {"htmldoc": HTML}  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]


def test_agent_setting_outputs_type_fails() -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        outputs={"links": list[str]},
    )
    with pytest.raises(
        AttributeError,
        match=(
            r"You cannot change the outputs type\. "
            r"Please use the constructor instead\."
        ),
    ):
        agent.outputs_type = "list"


def test_agent_fails_inputs_and_starting_variables(html_document: HTML) -> None:
    with pytest.raises(
        ValueError, match="You provided both 'inputs' and 'starting_variables'"
    ):
        _ = StrictlyTypedAgent(
            task="Get all the links from the page",
            actions=[html_find_all, get_attributes_from_list],
            starting_variables=[html_document],
            inputs={"input": HTML},
        )


def test_agent_handle_simple_callable() -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[simple_callable],
        starting_variables=None,
    )
    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()
    assert type(agent.actions[0]) is TypedAction


def test_agent_handle_action_subclass() -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[ActionTest3],
        starting_variables=None,
    )
    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()
    assert issubclass(type(agent.actions[0]), Action)


def test_agent_handle_starting_variables_dict(html_document: HTML) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables={"html_doc": html_document},
    )
    expected_variables = OrderedDict(
        [
            (
                "html_doc",
                RuntimeVariable("html_doc", html_document, imported=True),
            )
        ]
    )
    _ = agent._initialize_run()
    assert agent.variables == expected_variables


def test_agent_handle_no_vars_and_no_compatible_actions() -> None:
    agent = StrictlyTypedAgent(
        task=(
            "Get all the links from the page, and "
            "return the HTML documents and the links"
        ),
        actions=[html_find_all, get_attributes_from_list],
        outputs={"page": HTML, "links": list[str]},
        starting_variables=None,
    )
    with pytest.raises(NoAvailableActionsError):
        _ = agent._initialize_run()


def test_agent_handle_empty_action_list() -> None:
    with pytest.raises(EmptyActionListError):
        _ = StrictlyTypedAgent(
            task="Get all the links from the page",
            actions=[],
            starting_variables=None,
        )


def test_agent_handle_empty_output(html_document: HTML) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
        outputs=None,
    )
    assert agent.outputs == OrderedDict({})


def test_agent_handle_output_empty_list(html_document: HTML) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
        outputs=[],
    )
    _ = agent._initialize_run()
    assert agent.outputs == OrderedDict({})
    assert agent.unavailable_actions == [get_attributes_from_list]


def test_agent_handle_output_dict(html_document: HTML) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
        outputs={"links": list[str]},
    )
    assert agent.outputs == OrderedDict({"links": list[str]})


def test_agent_handle_output_list(html_document: HTML) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
        outputs=[list[str]],
    )
    assert agent.outputs == OrderedDict({"result": list[str]})


@final
class CustomVar(LLMReprProvider):
    def __init__(self, value: str) -> None:
        self.value = value

    @override
    def llm_repr(self) -> str:
        return self.value + " (custom repr)"


@final
class CustomImageVar(LLMImageReprProvider):
    def __init__(self, value: str) -> None:
        self.value = value

    @override
    def llm_image_repr(self) -> tuple[str, str]:
        return (self.value, "image_repr")


def test_llm_repr_len_propagate_and_custom_repr(html_document: HTML) -> None:
    """Test max_var_repr_len propagates and LLMReprProvider."""
    big_a = "a" * 1000
    big_b = CustomVar("b" * 20)
    big_c = CustomImageVar("c" * 20)
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables={
            "html_doc": html_document,
            "example_str": big_a,
            "custom_var": big_b,
            "custom_image_var": big_c,
        },
        max_var_repr_len=10,
    )
    expected_variables = OrderedDict(
        [
            (
                "html_doc",
                RuntimeVariable(
                    "html_doc",
                    html_document,
                    imported=True,
                    max_var_repr_len=10,
                ),
            ),
            (
                "example_str",
                RuntimeVariable(
                    "example_str",
                    big_a,
                    imported=True,
                    max_var_repr_len=10,
                ),
            ),
            (
                "custom_var",
                RuntimeVariable(
                    "custom_var",
                    big_b,
                    imported=True,
                    max_var_repr_len=10,
                ),
            ),
            (
                "custom_image_var",
                RuntimeVariable(
                    "custom_image_var",
                    big_c,
                    imported=True,
                    max_var_repr_len=10,
                ),
            ),
        ]
    )
    expected_repr_example_str = (
        (repr(big_a)[:10] + "... " + "(truncated after 10 characters)"),
        None,
    )
    expected_repr_custom_var = (
        big_b.llm_repr()[:10] + "... " + "(truncated after 10 characters)",
        None,
    )
    expected_repr_custom_image_var = (
        big_c.llm_image_repr()[0][:10]
        + "... "
        + "(truncated after 10 characters)",
        big_c.llm_image_repr()[1],
    )
    _ = agent._initialize_run()
    assert agent.variables == expected_variables
    assert llm_repr(big_a, max_var_repr_len=10) == expected_repr_example_str
    assert (
        agent.variables["example_str"].value_repr == expected_repr_example_str
    )
    assert agent.variables["custom_var"].value_repr == expected_repr_custom_var
    assert (
        agent.variables["custom_image_var"].value_repr
        == expected_repr_custom_image_var
    )


def test_detect_user_provided_vars_with_n(html_document: HTML) -> None:
    """Test retrieve_value_at_step."""
    thirty_two = 32
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables={
            "html_doc": html_document,
            "html_0": html_document,
            f"htmldoc_{thirty_two}": html_document,
        },
    )
    _ = agent._initialize_run()
    assert agent.state.vars_fallback_counter["html"] == 0
    assert agent.state.vars_fallback_counter["htmldoc"] == thirty_two


def test_repr_at_step(html_document: HTML) -> None:
    """Test repr_at_step."""
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables={"html_doc": html_document},
    )
    _ = agent._initialize_run()
    assert agent.state.repr_at_step("html_doc", 0) == llm_repr(html_document)
    assert agent.state.repr_at_step("html_doc", 1) == llm_repr(html_document)
    assert agent.state.repr_at_step("html_doc", -1) == llm_repr(html_document)


def test_repr_at_step_errors(html_document: HTML) -> None:
    """Test repr_at_step."""
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables={"html_doc": html_document},
    )
    _ = agent._initialize_run()
    with pytest.raises(
        InvalidStepNumberError, match="Step number must be 0 or more"
    ):
        _ = agent.state.repr_at_step("html_doc", -4)

    agent.variables["html_doc"].value_repr_history = [
        (10, llm_repr(html_document))
    ]
    with pytest.raises(
        InvalidStepNumberError,
        match="The variable was not yet defined at step 0",
    ):
        _ = agent.state.repr_at_step("html_doc", 0)


def test_remove_var_from_compat_matrix(html_document: HTML) -> None:
    """Test repr_at_step."""
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables={"html_doc": html_document},
    )
    _ = agent._initialize_run()
    expected_compat_matrix: dict[str, set[str]] = {
        "get_attributes_from_list$attr": set(),
        "get_attributes_from_list$elements": set(),
        "html_find_all$attrs_pairs": set(),
        "html_find_all$class_": set(),
        "html_find_all$href": set(),
        "html_find_all$html": {"html_doc"},
        "html_find_all$id": set(),
        "html_find_all$tag": set(),
        "html_find_all$treat_as_regex": set(),
        "terminate$success": set(),
        "terminate$result": {"html_doc"},
    }
    assert (
        agent.last_run.runtime.compatible_variables_matrix
        == expected_compat_matrix
    )
    # We modify the matrix on purpose
    agent.last_run.runtime.compatible_variables_matrix["html_find_all$id"] = {
        "html_doc"
    }
    # But it doesn't matter, because it's removed from the matrix
    # after we run it through Runtime.compute_compatible_variables_matrix
    new_compat_matrix = (
        agent.last_run.runtime.compute_compatible_variables_matrix(
            agent.last_run.runtime.state.variables,
            agent.last_run.runtime.parameter_validation_model,
            from_existing=agent.last_run.runtime.compatible_variables_matrix,
        )
    )
    assert new_compat_matrix == expected_compat_matrix


# This function can be called even without variables
@action
def add_two_numbers_and_two_as_well(a: int, b: int) -> int:  # pragma: no cover
    return a + b + 2


def test_agent_handle_starting_variables_none() -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
    )
    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()


def test_llm_repr_provider_is_abstract() -> None:
    """Test LLMReprProvider is abstract."""
    with pytest.raises(
        TypeError,
        match="Can't instantiate abstract class LLMReprProvider",
    ):
        _ = LLMReprProvider()  # type: ignore[misc] # pyright: ignore[reportAbstractUsage]


class ActionTestPandas(Action):
    """Test action class #2"""

    maybe_df: pd.DataFrame | None = None

    @Action.function
    def action_function_2(self, new_df: pd.DataFrame) -> pd.DataFrame:
        """Test action function #2.0

        Args:
            new_df: A pandas DataFrame

        Returns:
            The same DataFrame
        """
        self.maybe_df = new_df
        return new_df


def test_agent_one_input_one_output(html_document: HTML) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all],
        starting_variables=[html_document],
        outputs=HTML,
    )
    _ = agent._initialize_run()
    assert agent.variables == OrderedDict(
        [("html_0", RuntimeVariable("html_0", html_document, imported=True))]
    )
    assert agent.outputs == OrderedDict([("result", HTML)])


def test_agent_non_recipe_action(caplog: pytest.LogCaptureFixture) -> None:
    """Test a non-recipe action is handled correctly."""
    offending_action = ActionTestPandas(direct_execute=False)
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
    _ = offending_action(new_df=df)

    # Check that the warning is printed
    with caplog.at_level(logging.WARNING):
        agent = Agent(
            task="Get all the links from the page",
            actions=[offending_action, simple_callable],
            starting_variables=None,
        )
    assert (
        "You can run the agent, but you will NOT be able to write a recipe"
        in caplog.records[-1].msg
    )
    assert "ActionTestPandas (1st in your list)" in caplog.records[-1].msg
    assert (
        "Some of its attributes have changed, and these"
        " new attributes are not JSON serializable."
    ) in caplog.records[-1].msg

    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()
    assert agent.actions[0].retrievability_info.recipe_retrievable is False
    assert (
        agent.actions[0].retrievability_info.reason_why_not_retrievable
        == "changes_not_json_serializable"
    )


def test_agent_non_recipe_action_locals(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Test a non-recipe action is handled correctly."""

    def offending_action(  # pragma: no cover
        x: int,  # pyright: ignore[reportUnusedParameter]
    ) -> None:
        pass

    # Check that the warning is printed
    with caplog.at_level(logging.WARNING):
        agent = Agent(
            task="Get all the links from the page",
            actions=[offending_action, simple_callable],
            starting_variables=None,
        )
    assert (
        "Parameter x was not found in the docstring." in caplog.records[-4].msg
    )
    assert (
        "Parameter arg0 was not found in the docstring."
        in caplog.records[-3].msg
    )
    assert (
        "Parameter arg1 was not found in the docstring."
        in caplog.records[-2].msg
    )
    assert (
        "You can run the agent, but you will NOT be able to write a recipe"
        in caplog.records[-1].msg
    )
    assert (
        "test_agent_non_recipe_action_locals.<locals>.offending_action"
        in caplog.records[-1].msg
    )
    assert "It is within the locals of a function." in caplog.records[-1].msg

    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()
    assert agent.actions[0].retrievability_info.recipe_retrievable is False
    assert (
        agent.actions[0].retrievability_info.reason_why_not_retrievable
        == "within_locals"
    )


def test_agent_custom_model_name() -> None:
    """Test a custom model is handled correctly."""
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
        model="gpt-4o",
    )
    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()
    default_model = agent.run_config.preferred_model
    assert default_model is not None
    assert default_model == "gpt-4o"


def test_agent_custom_model() -> None:
    """Test a custom model is handled correctly."""
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
        model=OpenAIModel(model_name="gpt-o1-mini"),
    )
    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()
    default_model = agent.run_config.preferred_model
    assert isinstance(default_model, OpenAIModel)
    assert default_model.config.model_name == "gpt-o1-mini"


def test_agent_last_run_with_no_run() -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
    )
    with pytest.raises(
        AttributeError,
        match=(
            r"You have not run the agent yet\. Please run "
            "the agent before accessing the last run."
        ),
    ):
        _ = agent.last_run

    with pytest.raises(
        AttributeError,
        match=(
            r"You have not run the agent yet\. Please run "
            r"the agent before accessing the last run\."
        ),
    ):
        _ = agent.current_prompt


def test_agent_set_actions_while_running() -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
    )
    agent.running = True
    with pytest.raises(
        AttributeError,
        match=(
            r"You cannot change the actions while the agent is running\. "
            "Please wait for the agent to finish running before changing "
            r"the actions\."
        ),
    ):
        agent.actions = [add_two_numbers_and_two_as_well]


def test_agent_pass_inputs_to_initialize_run(
    html_document: HTML,
) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs={"htmldoc": HTML},
        outputs={"links": list[str]},
    )
    _ = agent._initialize_run(htmldoc=html_document)
    assert agent.variables == OrderedDict(
        [("htmldoc", RuntimeVariable("htmldoc", html_document, imported=True))]
    )


def test_agent_pass_inputs_list_to_initialize_run(
    html_document: HTML,
) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs=[HTML],
        outputs={"links": list[str]},
    )
    _ = agent._initialize_run(html_document)
    assert agent.variables == OrderedDict(
        [("html_0", RuntimeVariable("html_0", html_document, imported=True))]
    )


def test_agent_pass_wrong_size_inputs_list_to_initialize_run(
    html_document: HTML,
) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs=[HTML],
        outputs={"links": list[str]},
    )
    with pytest.raises(
        ValueError,
        match=(r"zip\(\) argument 2 is longer"),
    ):
        _ = agent._initialize_run(html_document, html_document)


def test_agent_pass_inputs_to_agent_that_does_not_accept_them(
    html_document: HTML,
) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        outputs={"links": list[str]},
    )
    with pytest.raises(
        WrongArgsToAgentRunError,
        match=("You provided inputs, but the agent does not expect"),
    ):
        _ = agent._initialize_run(htmldoc=html_document)


def test_agent_more_than_one_input_passed_to_initialize_run(
    html_document: HTML,
) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs=HTML,
        outputs={"links": list[str]},
    )
    with pytest.raises(
        WrongArgsToAgentRunError,
        match=("You provided more than one input, but the agent "),
    ):
        _ = agent._initialize_run(html_document, html_document)


def test_agent_singleton_inputs_no_args_passed() -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs=HTML,
        outputs={"links": list[str]},
    )
    with pytest.raises(
        WrongArgsToAgentRunError,
        match=(
            r"You provided no inputs, but the agent expects one input\. "
            r"Please provide the input\."
        ),
    ):
        _ = agent._initialize_run()


def test_agent_singleton_input(
    html_document: HTML,
) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs=HTML,
        outputs={"links": list[str]},
    )
    _ = agent._initialize_run(html_document)
    assert agent.variables == OrderedDict(
        [("html_0", RuntimeVariable("html_0", html_document, imported=True))]
    )


def test_agent_singleton_inputs_and_keyword_arguments(
    html_document: HTML,
) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs=HTML,
        outputs={"links": list[str]},
    )
    # This works
    _ = agent._initialize_run(html_0=html_document)

    # This fails
    with pytest.raises(
        WrongArgsToAgentRunError,
        match=(
            "Your agent expects one input, "
            r"whose auto-generated name is html_0\."
            "\n"
            "You provided an input with name"
            r" html_1\."
            "\n"
            "Please provide the input with the correct name,"
            r" or just pass the input without the keyword\."
        ),
    ):
        _ = agent._initialize_run(html_1=html_document)


def test_agent_list_inputs_and_keyword_arguments(
    html_document: HTML,
) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs=[HTML],
        outputs={"links": list[str]},
    )
    with pytest.raises(
        WrongArgsToAgentRunError,
        match=(
            "You provided keyword arguments, but the agent expects "
            r"a list of inputs\. Please provide the inputs as a list\."
        ),
    ):
        _ = agent._initialize_run(html_1=html_document)


def test_agent_wrong_keyword_inputs(
    html_document: HTML,
) -> None:
    agent = StrictlyTypedAgent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs={"htmldoc": HTML, "html_1": HTML},
        outputs={"links": list[str]},
    )
    with pytest.raises(
        WrongArgsToAgentRunError,
        match=(
            "The inputs you provided do not match the expected "
            "inputs. Please provide the inputs with the"
            r" correct names\."
            "\n"
            r"Expected inputs: \['htmldoc', 'html_1'\]"
            "\n"
            r"Provided inputs: \['html_0'\]"
        ),
    ):
        _ = agent._initialize_run(html_0=html_document)


def test_agent_changes_actions_while_running() -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
    )
    agent.running = True
    with pytest.raises(
        AttributeError,
        match=(
            r"You cannot change the actions while the agent is running\. "
            "Please wait for the agent to finish running before changing "
            r"the actions\."
        ),
    ):
        agent.actions = [*agent.actions, simple_callable]  # type: ignore[list-item]


def test_agent_changes_actions_not_while_running() -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
    )
    agent.running = False
    old_actions = [*agent.actions]
    agent.actions = [*agent.actions, simple_callable]  # type: ignore[list-item]
    assert len(agent.actions) == len(old_actions) + 1
    _ = agent._initialize_run()
    assert len(agent.available_actions) == len(old_actions) + 1


def test_agent_changes_outputs_while_running() -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
    )
    agent.running = True
    with pytest.raises(
        AttributeError,
        match=(
            r"You cannot change the outputs while the agent is running\. "
            r"Please wait for the agent to finish running before changing "
            r"the outputs\."
        ),
    ):
        agent.outputs = {"output": int}  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]


def test_agent_changes_outputs_not_while_running() -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
    )
    agent.running = False
    old_outputs = agent.outputs
    agent.outputs = {"output": int}  # type: ignore[assignment] # pyright: ignore[reportAttributeAccessIssue]
    assert agent.outputs != old_outputs
    assert agent.outputs == {"output": int}


def test_agent_none_predefined_inputs() -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
    )
    assert agent.task.inputs_are_predefined is False
    assert agent.task.predefined_inputs is None


def test_agent_some_predefined_inputs_and_switch_to_none() -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=[2],
    )
    assert agent.task.inputs_are_predefined is True
    assert agent.task.predefined_inputs == OrderedDict(
        {"int_0": RuntimeVariable("int_0", 2, imported=True)}
    )
    agent.task.predefined_inputs = None
    with pytest.raises(
        ValueError,
        match=(
            r"You provided predefined inputs, but they are None\. "
            r"This is a bug\. Please report it\."
        ),
    ):
        _ = agent._initialize_run()
