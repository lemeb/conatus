"""Test the documentation files.

This test checks:

* Code blocks in the markdown files.
* Code blocks in the top docstrings of Python files.
* Code blocks in the members of every class in the Python files. (For now,
the classes need to be passed manually, but I think I can automate this.)
"""
# TODO(lemeb): Refactor to a more comprehensive module
# CTUS-26

import ast
import inspect
import logging
import os
import sys
import types
from importlib import util
from pathlib import Path
from typing import TypeAlias

import pytest
from mktestdocs import (  # pyright: ignore[reportMissingTypeStubs]
    check_md_file,  # pyright: ignore[reportUnknownVariableType]
    grab_code_blocks,  # pyright: ignore[reportUnknownVariableType]
)
from mktestdocs.__main__ import (  # pyright: ignore[reportMissingTypeStubs]
    exec_python,  # pyright: ignore[reportUnknownVariableType]
)

from toolslurp.action import Action

logger = logging.getLogger("conatus")

this_directory: Path = Path(__file__).parent
docs_path: Path = this_directory / ".." / "docs"

#################
# ENSURE NO API CALLS
#################

# This key should be respected by all models.
os.environ["ALWAYS_USE_MOCK"] = "true"

#################
# MARKDOWN FILES
#################

all_files = docs_path.glob("**/*.md")

# TODO(lemeb): Fix the files that are excluded.
# My two cents: use a Markdown comment (<!-- no-exec -->) in the files.
# CTUS-23

files_to_exclude = [
    # The landing page and the real-world example pages excerpt scripts from
    # examples/ -- the excerpts are not self-contained, and the full scripts
    # drive live sites (and spend tokens when not mocked), so they are
    # showcases, not runnable-in-CI snippets.
    docs_path / "index.md",
    docs_path / "examples" / "edgar.md",
    docs_path / "examples" / "github_radar.md",
    docs_path / "examples" / "hn.md",
    docs_path / "internals" / "but_why.md",  # Lots of speculative code
    # Illustrative `if TYPE_CHECKING:` conformance snippet copied from the
    # source -- not a runnable example (references the concrete class defined
    # "in this file"). CTUS-23 will replace this list with a <!-- no-exec -->
    # marker.
    docs_path / "internals" / "runtime_protocols.md",
]
# Pages whose code blocks share state (mktestdocs `memory=True`). Currently
# empty: the last such page (explanation/browser.md) moved to drafts/.
files_that_need_memory: list[Path] = []

files_that_need_memory_with_exclusions = sorted(
    set(files_that_need_memory) - set(files_to_exclude)
)

files_that_dont_need_memory = sorted(
    set(all_files) - set(files_to_exclude) - set(files_that_need_memory)
)

files_memory_paths = [
    str(fpath.relative_to(docs_path))
    for fpath in files_that_need_memory_with_exclusions
]

files_no_memory_paths = [
    str(fpath.relative_to(docs_path)) for fpath in files_that_dont_need_memory
]


# Note the use of `str`, makes for pretty output
@pytest.mark.parametrize(
    "fpath", files_that_dont_need_memory, ids=files_no_memory_paths
)
def test_doc_markdown_no_memory(fpath: Path) -> None:
    """Check that the markdown files are good."""
    os.environ["ALWAYS_USE_MOCK"] = "true"
    check_md_file(fpath=fpath)


@pytest.mark.parametrize(
    "fpath", files_that_need_memory_with_exclusions, ids=files_memory_paths
)
def test_doc_markdown_memory(fpath: Path) -> None:
    """Check that the markdown files are good."""
    check_md_file(fpath=fpath, memory=True)


#################
# DOCSTRINGS
#################


def get_top_docstring(file_path: Path) -> str:
    """Get the top docstring from a file.

    Returns:
        The docstring (or an empty string)
    """
    with Path.open(file_path, encoding="utf-8") as file:
        file_content = file.read()

    module = ast.parse(file_content)
    docstring = ast.get_docstring(module)
    return docstring or ""


repo_root = this_directory / ".."
# Carved-out members keep their docstring code examples exercised from the root
# suite (they contain the bulk of the library's runnable examples).
# IMPORTANT: every workspace member's src dir MUST be listed here, or its
# docstring examples are silently dropped from collection. When carving out a
# new member under packages/, add its src dir to this list.
library_dirs = [
    repo_root / "src" / "conatus",
    repo_root / "packages" / "conatus_common" / "src" / "conatus_common",
    repo_root / "packages" / "conatus_browser" / "src" / "conatus_browser",
    repo_root / "packages" / "toolslurp" / "src" / "toolslurp",
    repo_root / "packages" / "conatus_llm" / "src" / "conatus_llm",
    repo_root / "packages" / "conatus_actions" / "src" / "conatus_actions",
    repo_root / "packages" / "conatus_core" / "src" / "conatus_core",
]
all_python_files: list[Path] = [
    fpath
    for library_dir in library_dirs
    for fpath in library_dir.glob("**/*.py")
]
logger.debug(f"Working with {len(all_python_files)} files.")
top_docstrings_with_path = [
    (get_top_docstring(fpath), fpath) for fpath in all_python_files
]


def docstrings_to_codeblocks(
    docstrings_with_path: list[tuple[str, Path]],
) -> list[tuple[list[str], Path]]:
    """Converts docstrings to codeblocks.

    Returns:
        A list of tuples of (codeblocks, path).
    """
    codeblocks_with_path: list[tuple[list[str], Path]] = []
    for docstring, path in docstrings_with_path:
        docstring_no_first_line = docstring.split("\n", 1)
        if len(docstring_no_first_line) == 1:
            continue
        codeblocks: list[str] = grab_code_blocks(docstring_no_first_line[1])
        if len(codeblocks) > 0:
            codeblocks_with_path.append((codeblocks, path))
    return codeblocks_with_path


codeblocks_with_path = docstrings_to_codeblocks(top_docstrings_with_path)

# Get repo-root-relative path for fpath (files come from multiple roots)
str_for_top_docstrings = [
    str(fpath.relative_to(repo_root)) for _, fpath in codeblocks_with_path
]


@pytest.mark.parametrize(
    "codeblocks_and_path", codeblocks_with_path, ids=str_for_top_docstrings
)
def test_top_docstrings(codeblocks_and_path: tuple[str, Path]) -> None:
    """Check that the top docstrings are good."""
    codeblocks, _ = codeblocks_and_path
    for block in codeblocks:
        exec_python(block)


def is_from_base_type(member: object) -> bool:
    base_types = (str, int, list, dict, set, tuple)
    return isinstance(member, types.MethodType) and isinstance(
        member.__self__, base_types
    )


def is_inherited_method(cls: type, name: str) -> bool:
    return any(hasattr(base, name) for base in cls.__bases__)


# Function to dynamically import a module from a file path
def import_module_from_file(filepath: Path) -> types.ModuleType:
    path = Path(Path(filepath).name)
    module_name = path.stem
    spec = util.spec_from_file_location(module_name, filepath)
    if spec is None:  # pragma: no cover
        msg = f"Could not import module from file: {filepath}"
        logger.error(msg)
        raise ImportError(msg)
    module = util.module_from_spec(spec)
    sys.modules[module_name] = module
    setattr(module, "__imported_for_testing__", True)  # noqa: B010
    # There's a fight between Ruff and pyright on the correct way of doing this.
    loader = spec.loader
    if loader is None:  # pragma: no cover
        msg = f"Could not import module from file (spec error): {filepath}"
        logger.error(msg)
        raise ImportError(msg)
    loader.exec_module(module)
    return module


# TODO(lemeb): Use `type` keyword argument when Python 3.11 is deprecated.
# CTUS-53

MemberType: TypeAlias = (
    types.MethodType | types.FunctionType | Action | type | property
)


def get_codeblock_members() -> list[tuple[list[str], MemberType]]:  # noqa: C901
    """
    Grabs the docstrings of any methods of any classes that are passed in.
    Overrides mktestdocs

    Raises:
        TypeError: If a supposed class is not actually a class.

    Returns:
        A list of tuples of (codeblocks, members)
    """
    docstrings: list[str] = []
    validated_members: list[MemberType] = []
    # Get all classes defined in all_python_files
    all_classes: list[tuple[ast.ClassDef, Path]] = []
    all_methods: list[tuple[ast.FunctionDef, Path]] = []
    for fpath in all_python_files:
        with Path.open(fpath, encoding="utf-8") as file:
            file_content = file.read()
        module = ast.parse(file_content)
        all_classes.extend(
            [
                (node, fpath)
                for node in module.body
                if isinstance(node, ast.ClassDef)
            ]
        )
        all_methods.extend(
            [
                (node, fpath)
                for node in module.body
                if isinstance(node, ast.FunctionDef)
            ]
        )
    for cls, filepath in all_classes:
        module_with_class = import_module_from_file(filepath)
        cl = getattr(module_with_class, cls.name)  # pyright: ignore[reportAny]
        if not isinstance(cl, type):  # pragma: no cover
            msg = f"Class {cls.name} from module {filepath} is not a class."
            logger.error(msg)
            raise TypeError(msg)
        if cl.__doc__:  # pragma: no branch
            # logger.debug(cl) # noqa: ERA001
            doc_split = cl.__doc__.split("\n", 1)
            docstrings.append(doc_split[1] if len(doc_split) > 1 else "")
            validated_members.append(cl)
        for name, member in inspect.getmembers(cl):  # pyright: ignore[reportAny]
            # Skip built-in and inherited methods
            if is_inherited_method(cl, name) or name.startswith("__"):
                continue
            # Skip if not a function or method or property
            if not isinstance(
                member, types.MethodType | types.FunctionType | property
            ):
                continue
            if member.__doc__:
                doc_split = member.__doc__.split("\n", 1)
                docstrings.append(doc_split[1] if len(doc_split) > 1 else "")
                validated_members.append(member)
    for func, filepath in all_methods:
        module_with_methods = import_module_from_file(filepath)
        fn = getattr(module_with_methods, func.name)  # pyright: ignore[reportAny]
        if not isinstance(
            fn, types.MethodType | types.FunctionType | Action
        ):  # pragma: no cover
            msg = f"Func {func.name} from module {filepath} is not a class."
            logger.error(msg)
            raise TypeError(msg)
        if fn.__doc__:
            doc_split = fn.__doc__.split("\n", 1)
            docstrings.append(doc_split[1] if len(doc_split) > 1 else "")
            validated_members.append(fn)
    blocks_and_members = [
        (grab_code_blocks(x[0]), x[1])
        for x in zip(docstrings, validated_members, strict=False)
    ]
    return list(filter(lambda x: len(x[0]) > 0, blocks_and_members))


# This retrieves all methods/properties that have a docstring.
member_codeblocks = get_codeblock_members()
str_for_members: list[str] = []
for _, member in member_codeblocks:
    if isinstance(member, property):
        fget = member.fget
        assert fget is not None, "Property has no getter."
        str_for_members.append(f"{getattr(fget, '__qualname__', 'fget')}")
    else:
        str_for_members.append(str(getattr(member, "__qualname__", "member")))


# Note the use of `__qualname__`, makes for pretty output
@pytest.mark.parametrize("b_and_m", member_codeblocks, ids=str_for_members)
def test_member(b_and_m: tuple[list[str], type]) -> None:
    blocks, _ = b_and_m
    for block in blocks:
        os.environ["ALWAYS_USE_MOCK"] = "true"
        exec_python(block)
