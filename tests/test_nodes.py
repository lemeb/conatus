"""
Tests for the DOMNode class and related functions.

Here, we use two websites to test the DOMNode class and related functions:
- example.com
- inputtypes.com

For both websites, the DOM is preloaded and saved as JSON files in the fixtures
directory.

Example.com is the main website we use for testing. Inputtypes.com is used to
test the input and clickable elements.
"""

import logging
from pathlib import Path

import pytest

from conatus.utils.browser.dom_types.chrome import ChromeDOM
from conatus.utils.browser.dom_types.nodes import DOMNode
from conatus.utils.browser.processing.dom import (
    create_all_dom_nodes,
)
from conatus.utils.browser.processing.draw import (
    NodeInputClick,
    get_input_click_nodes,
    html_description_for_llm,
)

logger = logging.getLogger("conatus")

ChromeAllDOMNodesType = tuple[
    list[DOMNode], dict[int, DOMNode], dict[int, DOMNode], int
]

##############
# EXAMPLE.COM
##############


FIXTURE_FOLDER: Path = Path(__file__).parent / "fixtures"


@pytest.fixture()
def example_com_json_file() -> Path:
    return FIXTURE_FOLDER / "example.com_dom.json"


@pytest.fixture()
def example_com_node_repr_file() -> Path:
    return FIXTURE_FOLDER / "example.com_node_rep.txt"


@pytest.fixture()
def example_com_sample_node_str(example_com_node_repr_file: Path) -> str:
    s = ""
    with Path.open(example_com_node_repr_file, "r") as f:
        s = f.read()
    # Remove the newline character at the end
    return s[:-1]


@pytest.fixture()
def example_com_sample_node_repr() -> str:
    return "<meta>"


@pytest.fixture()
def example_com_json_width() -> int:
    return 1100


def test_import_dom_from_json(example_com_json_file: Path) -> None:
    dom = ChromeDOM.from_json(example_com_json_file)
    assert isinstance(dom, ChromeDOM)
    assert isinstance(dom.documents, list)
    assert isinstance(dom.strings, list)
    assert isinstance(dom.snapshot, dict)
    # We trust Pydantic for the rest...


def test_import_dom_from_json_wrong_path() -> None:
    with pytest.raises(FileNotFoundError):
        ChromeDOM.from_json(Path("wrong_path"))


def test_import_dom_from_json_not_a_dict() -> None:
    with pytest.raises(TypeError, match="Expected a dictionary"):
        ChromeDOM.from_json(FIXTURE_FOLDER / "not_a_dict.json")


@pytest.fixture()
def example_com_dom(example_com_json_file: Path) -> ChromeDOM:
    return ChromeDOM.from_json(example_com_json_file)


def test_conversion_to_dom_nodes(
    example_com_dom: ChromeDOM, example_com_json_width: float
) -> None:
    nodes, input_elements, clickable_elements, elements_count = (
        create_all_dom_nodes(example_com_dom, example_com_json_width)
    )


@pytest.fixture()
def example_com_dom_nodes_etc(
    example_com_dom: ChromeDOM, example_com_json_width: float
) -> ChromeAllDOMNodesType:
    return create_all_dom_nodes(example_com_dom, example_com_json_width)


@pytest.fixture()
def example_com_dom_nodes(
    example_com_dom_nodes_etc: ChromeAllDOMNodesType,
) -> list[DOMNode]:
    return example_com_dom_nodes_etc[0]


@pytest.fixture()
def example_com_dom_sample_node(
    example_com_dom_nodes: list[DOMNode],
) -> DOMNode:
    return example_com_dom_nodes[10]


def test_dom_node_repr(
    example_com_dom_sample_node: DOMNode, example_com_sample_node_repr: str
) -> None:
    assert repr(example_com_dom_sample_node) == example_com_sample_node_repr


def test_dom_node_str(
    example_com_dom_sample_node: DOMNode, example_com_sample_node_str: str
) -> None:
    if str(example_com_dom_sample_node) != example_com_sample_node_str:
        logger.error(f"Got: {example_com_dom_sample_node!s}")
        assert str(example_com_dom_sample_node) == example_com_sample_node_str


##############
# EXAMPLE.COM
##############


@pytest.fixture()
def inputtypes_com_json_file() -> Path:
    return FIXTURE_FOLDER / "inputtypes.com_dom.json"


@pytest.fixture()
def inputtypes_com_description_file() -> Path:
    return FIXTURE_FOLDER / "inputtypes.com_html_desc_llm.txt"


@pytest.fixture()
def inputtypes_com_json_width() -> int:
    return 1100


@pytest.fixture()
def inputtypes_com_dom(inputtypes_com_json_file: Path) -> ChromeDOM:
    return ChromeDOM.from_json(inputtypes_com_json_file)


@pytest.fixture()
def inputtypes_input_element_data() -> tuple[int, dict[str, str]]:
    return 5, {
        "id": "1716389868932-isRequired",
        "name": "isRequired",
        "type": "checkbox",
    }


@pytest.fixture()
def inputtypes_clickable_element_data() -> tuple[int, dict[str, str]]:
    return 4, {"class": "button input-item__submit-button", "type": "submit"}


@pytest.fixture()
def inputtypes_element_count() -> int:
    return 6


@pytest.fixture()
def inputtypes_com_dom_nodes_etc(
    inputtypes_com_dom: ChromeDOM, inputtypes_com_json_width: float
) -> ChromeAllDOMNodesType:
    return create_all_dom_nodes(inputtypes_com_dom, inputtypes_com_json_width)


@pytest.fixture()
def inputtypes_com_input_elements(
    inputtypes_com_dom_nodes_etc: ChromeAllDOMNodesType,
) -> dict[int, DOMNode]:
    return inputtypes_com_dom_nodes_etc[1]


@pytest.fixture()
def inputtypes_com_clickable_elements(
    inputtypes_com_dom_nodes_etc: ChromeAllDOMNodesType,
) -> dict[int, DOMNode]:
    return inputtypes_com_dom_nodes_etc[2]


@pytest.fixture()
def inputtypes_com_elements_count(
    inputtypes_com_dom_nodes_etc: ChromeAllDOMNodesType,
) -> int:
    return inputtypes_com_dom_nodes_etc[3]


@pytest.fixture()
def inputtypes_com_input_click_nodes(
    inputtypes_com_input_elements: dict[int, DOMNode],
    inputtypes_com_clickable_elements: dict[int, DOMNode],
) -> NodeInputClick:
    return get_input_click_nodes(
        inputtypes_com_input_elements, inputtypes_com_clickable_elements
    )


@pytest.fixture()
def inputtypes_com_html_description_for_llm(
    inputtypes_com_input_click_nodes: NodeInputClick,
) -> str:
    return html_description_for_llm(inputtypes_com_input_click_nodes)


def test_input_elements(
    inputtypes_com_input_elements: dict[int, DOMNode],
    inputtypes_input_element_data: tuple[int, dict[str, str]],
) -> None:
    key, data = inputtypes_input_element_data
    assert list(inputtypes_com_input_elements.keys()) == [3, 5]
    node = inputtypes_com_input_elements[key]
    for k, v in data.items():
        assert node.attributes[k] == v


def test_clickable_elements(
    inputtypes_com_clickable_elements: dict[int, DOMNode],
    inputtypes_clickable_element_data: tuple[int, dict[str, str]],
) -> None:
    key, data = inputtypes_clickable_element_data
    assert list(inputtypes_com_clickable_elements.keys()) == list(range(6))
    node = inputtypes_com_clickable_elements[key]
    for k, v in data.items():
        assert node.attributes[k] == v


def test_elements_count(
    inputtypes_com_elements_count: int, inputtypes_element_count: int
) -> None:
    assert inputtypes_com_elements_count == inputtypes_element_count


def test_html_description_for_llm(
    inputtypes_com_html_description_for_llm: str,
    inputtypes_com_description_file: Path,
) -> None:
    s = ""
    with Path.open(inputtypes_com_description_file, "r") as f:
        s = f.read()
    assert s == inputtypes_com_html_description_for_llm
