"""Test the `Agent` class."""
# pyright: reportPrivateUsage=false

import os
from collections import OrderedDict
from typing import final, override

import pandas as pd
import pytest

from conatus import action
from conatus.actions.action import Action, TypedAction
from conatus.actions.preloaded.html_actions import (
    HTML,
    get_attributes_from_list,
    html_find_all,
)
from conatus.agents.agent import Agent
from conatus.agents.models.open_ai import OpenAIModel
from conatus.agents.print import LLMReprProvider, llm_repr
from conatus.agents.state import AgentVariable
from conatus.utils.errors import (
    EmptyActionListError,
    InvalidStepNumberError,
    NoAvailableActionsError,
    NotRetrievableActionLacksReasonError,
    OpenAIAPIKeyMissingError,
)
from tests.fixtures.raw_functions import ActionTest3

from .utils import fixtures_folder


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
    _ = os.environ.pop("OPENAI_API_KEY", None)
    with pytest.raises(OpenAIAPIKeyMissingError):
        _ = Agent(
            task="Get all the links from the page",
            actions=[html_find_all],
            starting_variables=[html_document],
        )
    os.environ["OPENAI_API_KEY"] = "fake"


def test_agent_handle_starting_variables(html_document: HTML) -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
    )
    _ = agent._initialize_run()
    expected_variables = OrderedDict(
        [("html_0", AgentVariable("html_0", html_document, imported=True))]
    )
    assert agent.variables == expected_variables
    assert agent._inputs_are_predefined is True
    assert agent._predefined_inputs == [html_document]


def test_agent_handle_inputs() -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        inputs={"html_0": HTML},
    )
    assert agent._inputs_are_predefined is False
    assert agent._predefined_inputs is None


def test_agent_fails_inputs_and_starting_variables(html_document: HTML) -> None:
    with pytest.raises(
        ValueError, match="You provided both 'inputs' and 'starting_variables'"
    ):
        _ = Agent(
            task="Get all the links from the page",
            actions=[html_find_all, get_attributes_from_list],
            starting_variables=[html_document],
            inputs={"html_0": HTML},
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
    agent = Agent(
        task="Get all the links from the page",
        actions=[ActionTest3],
        starting_variables=None,
    )
    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()
    assert issubclass(type(agent.actions[0]), Action)


def test_agent_handle_starting_variables_dict(html_document: HTML) -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables={"html_doc": html_document},
    )
    expected_variables = OrderedDict(
        [("html_doc", AgentVariable("html_doc", html_document, imported=True))]
    )
    _ = agent._initialize_run()
    assert agent.variables == expected_variables


def test_agent_handle_no_vars_and_no_compatible_actions() -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=None,
    )
    with pytest.raises(NoAvailableActionsError):
        _ = agent._initialize_run()


def test_agent_handle_empty_action_list() -> None:
    with pytest.raises(EmptyActionListError):
        _ = Agent(
            task="Get all the links from the page",
            actions=[],
            starting_variables=None,
        )


def test_agent_handle_empty_output(html_document: HTML) -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
        outputs=None,
    )
    assert agent.outputs == OrderedDict()


def test_agent_handle_output_empty_list(html_document: HTML) -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
        outputs=[],
    )
    _ = agent._initialize_run()
    assert agent.outputs == OrderedDict()
    assert agent.available_actions == [html_find_all]
    assert agent.unavailable_actions == [get_attributes_from_list]


def test_agent_handle_output_dict(html_document: HTML) -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
        outputs={"links": list[str]},
    )
    assert agent.outputs == OrderedDict({"links": list[str]})


def test_agent_handle_output_list(html_document: HTML) -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
        outputs=[list[str]],
    )
    assert agent.outputs == OrderedDict({"output_0": list[str]})


@final
class CustomVar(LLMReprProvider):
    def __init__(self, value: str) -> None:
        self.value = value

    @override
    def llm_repr(self) -> str:
        return self.value + " (custom repr)"


def test_llm_repr_len_propagate_and_custom_repr(html_document: HTML) -> None:
    """Test max_var_repr_len propagates and LLMReprProvider."""
    big_a = "a" * 1000
    big_b = CustomVar("b" * 20)
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables={
            "html_doc": html_document,
            "example_str": big_a,
            "custom_var": big_b,
        },
        max_var_repr_len=10,
    )
    expected_variables = OrderedDict(
        [
            (
                "html_doc",
                AgentVariable(
                    "html_doc",
                    html_document,
                    imported=True,
                    max_var_repr_len=10,
                ),
            ),
            (
                "example_str",
                AgentVariable(
                    "example_str",
                    big_a,
                    imported=True,
                    max_var_repr_len=10,
                ),
            ),
            (
                "custom_var",
                AgentVariable(
                    "custom_var",
                    big_b,
                    imported=True,
                    max_var_repr_len=10,
                ),
            ),
        ]
    )
    expected_repr_example_str = (
        repr(big_a)[:10] + "... " + "(truncated after 10 characters)"
    )
    expected_repr_custom_var = big_b.llm_repr()
    _ = agent._initialize_run()
    assert agent.variables == expected_variables
    assert llm_repr(big_a, max_var_repr_len=10) == expected_repr_example_str
    assert (
        agent.variables["example_str"].value_repr == expected_repr_example_str
    )
    assert agent.variables["custom_var"].value_repr == expected_repr_custom_var


def test_detect_user_provided_vars_with_n(html_document: HTML) -> None:
    """Test retrieve_value_at_step."""
    thirty_two = 32
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables={
            "html_doc": html_document,
            "html_0": html_document,
            f"htmldoc_{thirty_two}": html_document,
        },
    )
    _ = agent._initialize_run()
    assert agent.state.vars_type_counter["html"] == 0
    assert agent.state.vars_type_counter["htmldoc"] == thirty_two


def test_repr_at_step(html_document: HTML) -> None:
    """Test repr_at_step."""
    agent = Agent(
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
    agent = Agent(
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


# This function can be called even without variables
@action
def add_two_numbers_and_two_as_well(a: int, b: int) -> int:  # pragma: no cover
    return a + b + 2


def test_agent_handle_starting_variables_none() -> None:
    agent = Agent(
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


def test_agent_non_recipe_action() -> None:
    """Test a non-recipe action is handled correctly."""
    offending_action = ActionTestPandas(direct_execute=False)
    df = pd.DataFrame({"a": [1, 2, 3], "b": [4, 5, 6]})
    _ = offending_action(new_df=df)  # pyright: ignore[reportAny]
    agent = Agent(
        task="Get all the links from the page",
        actions=[offending_action, simple_callable],
        starting_variables=None,
    )
    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()
    assert agent.actions[0]._recipe_retrievable is False
    assert (
        agent.actions[0]._reason_why_not_retrievable
        == "changes_not_json_serializable"
    )


def test_agent_non_recipe_action_locals() -> None:
    """Test a non-recipe action is handled correctly."""

    def offending_action(  # pragma: no cover
        x: int,  # pyright: ignore[reportUnusedParameter]
    ) -> None:
        pass

    agent = Agent(
        task="Get all the links from the page",
        actions=[offending_action, simple_callable],
        starting_variables=None,
    )
    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()
    assert agent.actions[0]._recipe_retrievable is False
    assert agent.actions[0]._reason_why_not_retrievable == "within_locals"


def test_agent_non_recipe_action_chaos() -> None:
    """Test a non-recipe action is handled correctly."""

    @action
    def offending_action(x: int) -> int:  # pragma: no cover
        return x

    assert offending_action._recipe_retrievable is False
    assert offending_action._reason_why_not_retrievable == "within_locals"
    offending_action._reason_why_not_retrievable = None
    with pytest.raises(NotRetrievableActionLacksReasonError):
        _ = Agent(
            task="Get all the links from the page",
            actions=[offending_action, simple_callable],
            starting_variables=None,
        )


def test_agent_custom_model_name() -> None:
    """Test a custom model is handled correctly."""
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
        model="gpt-3.5-turbo",
    )
    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()
    assert agent.model.name == "gpt-3.5-turbo"


def test_agent_custom_model() -> None:
    """Test a custom model is handled correctly."""
    agent = Agent(
        task="Get all the links from the page",
        actions=[add_two_numbers_and_two_as_well],
        starting_variables=None,
        model=OpenAIModel("gpt-4.5-turbo"),
    )
    _ = agent._initialize_run()
    assert agent.variables == OrderedDict()
    assert agent.model.name == "gpt-4.5-turbo"
