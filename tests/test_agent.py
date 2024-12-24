"""Test the `Agent` class."""

from collections import OrderedDict
from typing import final, override

import pytest

from conatus import action
from conatus.actions.preloaded.html_actions import (
    HTML,
    get_attributes_from_list,
    html_find_all,
)
from conatus.agents.agent import Agent
from conatus.agents.print import LLMReprProvider, llm_repr
from conatus.agents.state import AgentVariable
from conatus.utils.errors import (
    EmptyActionListError,
    InvalidStepNumberError,
    NoAvailableActionsError,
)

from .utils import fixtures_folder


@pytest.fixture
def html_document() -> HTML:
    """Return an HTML document."""
    return HTML.from_file(str(fixtures_folder / "le_monde.html"))


def test_agent_handle_starting_variables(html_document: HTML) -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
    )
    expected_variables = OrderedDict(
        [("html_0", AgentVariable("html_0", html_document, imported=True))]
    )
    assert agent.variables == expected_variables


def test_agent_handle_starting_variables_dict(html_document: HTML) -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables={"html_doc": html_document},
    )
    expected_variables = OrderedDict(
        [("html_doc", AgentVariable("html_doc", html_document, imported=True))]
    )
    assert agent.variables == expected_variables


def test_agent_handle_no_vars_and_no_compatible_actions() -> None:
    with pytest.raises(NoAvailableActionsError):
        _ = Agent(
            task="Get all the links from the page",
            actions=[html_find_all, get_attributes_from_list],
            starting_variables=None,
        )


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
        output=None,
    )
    assert agent.output == OrderedDict()


def test_agent_handle_output_empty_list(html_document: HTML) -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
        output=[],
    )
    assert agent.output == OrderedDict()


def test_agent_handle_output_dict(html_document: HTML) -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
        output={"links": list[str]},
    )
    assert agent.output == OrderedDict({"links": list[str]})


def test_agent_handle_output_list(html_document: HTML) -> None:
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables=[html_document],
        output=[list[str]],
    )
    assert agent.output == OrderedDict({"output_0": list[str]})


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
    assert agent.state.vars_type_counter["html"] == 0
    assert agent.state.vars_type_counter["htmldoc"] == thirty_two


def test_repr_at_step(html_document: HTML) -> None:
    """Test repr_at_step."""
    agent = Agent(
        task="Get all the links from the page",
        actions=[html_find_all, get_attributes_from_list],
        starting_variables={"html_doc": html_document},
    )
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
    with pytest.raises(
        InvalidStepNumberError, match="Step number must be 0 or more"
    ):
        _ = agent.state.repr_at_step("html_doc", -4)

    agent.runtime.state.variables["html_doc"].value_repr_history = [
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
    assert agent.variables == OrderedDict()


def test_llm_repr_provider_is_abstract() -> None:
    """Test LLMReprProvider is abstract."""
    with pytest.raises(
        TypeError,
        match="Can't instantiate abstract class LLMReprProvider",
    ):
        _ = LLMReprProvider()  # type: ignore[misc] # pyright: ignore[reportAbstractUsage]
