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

from conatus_browser.browser.dom.chrome import ChromeDOM
from conatus_browser.browser.dom.nodes import DOMNode
from conatus_browser.browser.dom.processed import ProcessedDOM
from conatus_browser.browser.post_processing.draw import (
    NodeInputClick,
    get_input_click_nodes,
    html_description_for_llm,
)

from .utils import fixtures_folder

logger = logging.getLogger("conatus")


##############
# EXAMPLE.COM
##############


@pytest.fixture
def example_com_json_file() -> Path:
    return fixtures_folder / "example.com_dom.json"


@pytest.fixture
def example_com_node_repr_file() -> Path:
    return fixtures_folder / "example.com_node_rep.txt"


@pytest.fixture
def example_com_sample_node_str(example_com_node_repr_file: Path) -> str:
    s = ""
    with Path.open(example_com_node_repr_file, "r") as f:
        s = f.read()
    # Remove the newline character at the end
    return s[:-1]


@pytest.fixture
def example_com_sample_node_repr() -> str:
    return "<meta>"


@pytest.fixture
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
        _ = ChromeDOM.from_json(Path("wrong_path"))


def test_import_dom_from_json_not_a_dict() -> None:
    with pytest.raises(TypeError, match="Expected a dictionary"):
        _ = ChromeDOM.from_json(fixtures_folder / "not_a_dict.json")


@pytest.fixture
def example_com_dom(example_com_json_file: Path) -> ChromeDOM:
    return ChromeDOM.from_json(example_com_json_file)


@pytest.fixture
def example_com_dom_nodes_etc(
    example_com_dom: ChromeDOM, example_com_json_width: float
) -> ProcessedDOM:
    return ProcessedDOM.from_chrome_dom(example_com_dom, example_com_json_width)


@pytest.fixture
def example_com_dom_nodes(
    example_com_dom_nodes_etc: ProcessedDOM,
) -> list[DOMNode]:
    return example_com_dom_nodes_etc.nodes


@pytest.fixture
def example_com_dom_sample_node(
    example_com_dom_nodes: list[DOMNode],
) -> DOMNode:
    node = example_com_dom_nodes[10]
    node.uid = "fake_uid"
    return node


def test_dom_node_repr(
    example_com_dom_sample_node: DOMNode, example_com_sample_node_repr: str
) -> None:
    assert repr(example_com_dom_sample_node) == example_com_sample_node_repr


def test_dom_node_str(
    example_com_dom_sample_node: DOMNode, example_com_sample_node_str: str
) -> None:
    # If you need to debug, uncomment the following line
    # logger.error(f"Got: {example_com_dom_sample_node!s}") # noqa: ERA001
    assert str(example_com_dom_sample_node) == example_com_sample_node_str


##############
# INPUTTYPES.COM
##############


@pytest.fixture
def inputtypes_com_json_file() -> Path:
    return fixtures_folder / "inputtypes.com_dom.json"


@pytest.fixture
def inputtypes_com_description_file() -> Path:
    return fixtures_folder / "inputtypes.com_html_desc_llm.txt"


@pytest.fixture
def inputtypes_com_json_width() -> int:
    return 1100


@pytest.fixture
def inputtypes_com_dom(inputtypes_com_json_file: Path) -> ChromeDOM:
    return ChromeDOM.from_json(inputtypes_com_json_file)


def test_conversion_to_dom_nodes(
    inputtypes_com_dom: ChromeDOM, inputtypes_com_json_width: float
) -> None:
    processed_dom = ProcessedDOM.from_chrome_dom(
        inputtypes_com_dom, inputtypes_com_json_width
    )
    assert len(processed_dom.nodes) == 198  # noqa: PLR2004
    assert len(processed_dom.input_elements) == 2  # noqa: PLR2004
    assert len(processed_dom.clickable_elements) == 6  # noqa: PLR2004
    assert processed_dom.elements_count == 6  # noqa: PLR2004


@pytest.fixture
def inputtypes_input_element_data() -> tuple[int, dict[str, str]]:
    return 5, {
        "id": "1716389868932-isRequired",
        "name": "isRequired",
        "type": "checkbox",
    }


@pytest.fixture
def inputtypes_clickable_element_data() -> tuple[int, dict[str, str]]:
    return 4, {"class": "button input-item__submit-button", "type": "submit"}


@pytest.fixture
def inputtypes_element_count() -> int:
    return 6


@pytest.fixture
def inputtypes_com_dom_nodes_etc(
    inputtypes_com_dom: ChromeDOM, inputtypes_com_json_width: float
) -> ProcessedDOM:
    return ProcessedDOM.from_chrome_dom(
        inputtypes_com_dom, inputtypes_com_json_width
    )


@pytest.fixture
def inputtypes_com_input_elements(
    inputtypes_com_dom_nodes_etc: ProcessedDOM,
) -> dict[int, DOMNode]:
    return inputtypes_com_dom_nodes_etc.input_elements


@pytest.fixture
def inputtypes_com_clickable_elements(
    inputtypes_com_dom_nodes_etc: ProcessedDOM,
) -> dict[int, DOMNode]:
    return inputtypes_com_dom_nodes_etc.clickable_elements


@pytest.fixture
def inputtypes_com_elements_count(
    inputtypes_com_dom_nodes_etc: ProcessedDOM,
) -> int:
    return inputtypes_com_dom_nodes_etc.elements_count


@pytest.fixture
def inputtypes_com_input_click_nodes(
    inputtypes_com_input_elements: dict[int, DOMNode],
    inputtypes_com_clickable_elements: dict[int, DOMNode],
) -> dict[int, NodeInputClick]:
    return get_input_click_nodes(
        inputtypes_com_input_elements, inputtypes_com_clickable_elements
    )


@pytest.fixture
def inputtypes_com_html_description_for_llm(
    inputtypes_com_input_click_nodes: dict[int, NodeInputClick],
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


def test_inner_text_of_nodes(
    inputtypes_com_dom_nodes_etc: ProcessedDOM,
) -> None:
    # Ensuring we are retrieving an inner_text that is recursive
    nodes = inputtypes_com_dom_nodes_etc.nodes
    assert nodes[78].inner_text == "Test AllAdd InputSave"
