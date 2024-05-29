"""Test the documentation files.

This test checks:

* Code blocks in the markdown files.
* Code blocks in the top docstrings of Python files.
* Code blocks in the members of every class in the Python files. (For now,
the classes need to be passed manually, but I think I can automate this.)
"""

import ast
import inspect
import logging
from pathlib import Path

import pytest
from mktestdocs import (
    check_md_file,
    grab_code_blocks,
)
from mktestdocs.__main__ import exec_python

from conatus.utils.browser.dom_types.chrome import (
    ChromeDOM,
    ChromeDOMDocument,
    ChromeDOMIndexNoValue,
    ChromeDOMIndexValue,
    ChromeDOMLayout,
    ChromeDOMNodeData,
    ChromeDOMTextBoxes,
)
from conatus.utils.browser.dom_types.nodes import DOMNode, NodeRef, NodeTypeEnum
from conatus.utils.browser.full import FullBrowser
from conatus.utils.browser.simple import SimpleBrowser

logger = logging.getLogger("conatus")

this_directory: Path = Path(__file__).parent
docs_path: Path = this_directory / ".." / "docs"

#################
# MARKDOWN FILES
#################

all_files = docs_path.glob("**/*.md")

# TODO (lemeb): Fix the files that are excluded.
# CTUS-23

files_to_exclude = [
    docs_path / "a_tour" / "arl.md",  # Contains some fake code
    docs_path / "a_tour" / "action.md",  # Contains some fake code
    docs_path / "a_tour" / "recipes.md",  # Code not ready
    docs_path / "a_tour" / "raw.md",  # Code not ready
    docs_path / "explanation" / "action.md",  # Code not ready
    docs_path / "explanation" / "browser.md",  # Code not ready
]
files_that_need_memory = [docs_path / "explanation" / "browser.md"]

files_that_dont_need_memory = (
    set(all_files) - set(files_to_exclude) - set(files_that_need_memory)
)

files_that_need_memory_with_exclusions = set(files_that_need_memory) - set(
    files_to_exclude
)


# Note the use of `str`, makes for pretty output
@pytest.mark.parametrize("fpath", files_that_dont_need_memory, ids=str)
def test_doc_markdown_no_memory(fpath: Path) -> None:
    """Check that the markdown files are good."""
    check_md_file(fpath=fpath)


@pytest.mark.parametrize(
    "fpath", files_that_need_memory_with_exclusions, ids=str
)
def test_doc_markdown_memory(fpath: Path) -> None:
    """Check that the markdown files are good."""
    check_md_file(fpath=fpath, memory=True)


#################
# DOCSTRINGS
#################


def get_top_docstring(file_path: Path) -> str:
    """Get the top docstring from a file."""
    with Path.open(file_path, encoding="utf-8") as file:
        file_content = file.read()

    module = ast.parse(file_content)
    docstring = ast.get_docstring(module)
    return docstring if docstring else ""


library_dir = this_directory / ".." / "conatus"
all_python_files: list[Path] = list(library_dir.glob("**/*.py"))
logger.debug(f"Working with {len(all_python_files)} files.")
top_docstrings = [
    (get_top_docstring(fpath), fpath) for fpath in all_python_files
]
# Get relative path from library_dir for fpath
str_for_top_docstrings = [
    str(fpath.relative_to(library_dir)) for _, fpath in top_docstrings
]


@pytest.mark.parametrize(
    "docstring_and_path", top_docstrings, ids=str_for_top_docstrings
)
def test_top_docstrings(docstring_and_path: tuple[str, Path]) -> None:
    """Check that the top docstrings are good."""
    docstring, _ = docstring_and_path
    docstring_no_first_line = docstring.split("\n", 1)
    if len(docstring_no_first_line) == 1:
        return
    codeblocks = grab_code_blocks(docstring_no_first_line[1])
    for block in codeblocks:
        exec_python(block)


def get_codeblock_members(*classes: type) -> list[tuple[list[str], type]]:
    """
    Grabs the docstrings of any methods of any classes that are passed in.
    Overrides mktestdocs
    """
    docs: list[str] = []
    validated: list[type] = []
    for cl in classes:
        if cl.__doc__:
            doc_split = cl.__doc__.split("\n", 1)
            docs.append(doc_split[1] if len(doc_split) > 1 else "")
            validated.append(cl)
        for _, member in inspect.getmembers(cl):
            if member.__doc__:
                doc_split = member.__doc__.split("\n", 1)
                docs.append(doc_split[1] if len(doc_split) > 1 else "")
                validated.append(member)
    blocks_and_members = (
        (grab_code_blocks(x[0]), x[1])
        for x in zip(docs, validated, strict=False)
    )
    return list(filter(lambda x: len(x[0]) > 0, blocks_and_members))


# This retrieves all methods/properties that have a docstring.
member_codeblocks = get_codeblock_members(
    FullBrowser,
    ChromeDOM,
    ChromeDOMIndexValue,
    ChromeDOMIndexNoValue,
    ChromeDOMNodeData,
    ChromeDOMLayout,
    ChromeDOMTextBoxes,
    ChromeDOMDocument,
    SimpleBrowser,
    DOMNode,
    NodeRef,
    NodeTypeEnum,
)
str_for_members = [str(m[1].__qualname__) for m in member_codeblocks]


# Note the use of `__qualname__`, makes for pretty output
@pytest.mark.parametrize("b_and_m", member_codeblocks, ids=str_for_members)
def test_member(b_and_m: tuple[list[str], type]) -> None:
    blocks, _ = b_and_m
    for block in blocks:
        exec_python(block)
