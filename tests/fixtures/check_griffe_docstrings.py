"""Downloads and validates Griffe docstring style detection.

Downloads docstrings from Griffe's test suite to verify our style detection
implementation, since Mkdocstrings doesn't provide this feature natively. (See
the link below.)

We use this instead of our own test suite because Griffe's testing set is so
massive.

Two validation scenarios:
1. Docstrings with no detectable style: Printed to console (typically
   false negatives, not concerning)
2. Docstrings with incorrectly detected style: Launches PDB debugger (higher
   priority, requires investigation)

Requires manual review and PDB familiarity. Not intended for automated use.

See: https://github.com/mkdocstrings/griffe/blob/502084b1a24d615cc28d2904b8244e7b2cb7d6b2/docs/extensions/official/autodocstringstyle.md
"""

import ast
from dataclasses import dataclass
from pathlib import Path
from typing import (
    cast,
    override,  # Yes, you need Python 3.12+
)

import _griffe
import griffe  # noqa: F401 (we need to import griffe to properly import _griffe) # pyright: ignore[reportUnusedImport]
import requests

from conatus.actions.utils.docstring import infer_docstring_style

URL_TEMPLATE = "https://raw.githubusercontent.com/mkdocstrings/griffe/refs/heads/main/tests/test_docstrings/test_{}.py"
FORMATS = ["google", "numpy", "sphinx"]
THIS_DIR = Path(__file__).parent
FILENAME = THIS_DIR / "griffe_docstrings.py"
# Make the file if it doesn't exist
FILENAME.touch()


@dataclass
class ExtractedString:
    """Represents an extracted triple-quoted string and its metadata.

    Attributes:
        value: The string content.
        lineno: Line number where the string appears.
        col_offset: Column offset where the string starts.
    """

    value: str
    lineno: int
    col_offset: int


def get_triple_quoted_strings(source_code: str) -> list[ExtractedString]:
    """Extract triple-quoted strings.

    Args:
        source_code: Python source code to analyze.

    Returns:
        List of ExtractedString objects containing the extracted strings
        and their locations.
    """

    class StringVisitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.strings: list[ExtractedString] = []

        @override
        def visit_Call(self, node: ast.Call) -> None:
            """Visit function calls to find parse_google calls."""
            if (
                isinstance(node.func, ast.Name)
                and node.func.id == "parse_google"
                and node.args
            ):
                self.check_triple_quoted_value(node.args[0])
            self.generic_visit(node)

        @override
        def visit_Assign(self, node: ast.Assign) -> None:
            """Visit assignments to find 'docstring' variable assignments."""
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "docstring":
                    self.check_triple_quoted_value(node.value)
            self.generic_visit(node)

        def check_triple_quoted_value(self, node: ast.AST) -> None:
            """Check if a node represents a triple-quoted string literal.

            Args:
                node: AST node to check.
            """
            source_segment = ast.get_source_segment(source_code, node)
            if (
                isinstance(node, (ast.Constant))
                and isinstance(getattr(node, "value", None), str)
                and hasattr(node, "lineno")
                and source_segment
                and '"""' in source_segment
            ):
                value = cast("str", node.value)
                self.strings.append(
                    ExtractedString(
                        value=value,
                        lineno=node.lineno,
                        col_offset=node.col_offset,
                    )
                )

    tree = ast.parse(source_code)
    visitor = StringVisitor()
    visitor.visit(tree)
    return visitor.strings


def download_griffe_docstrings() -> dict[str, list[str]]:
    """Download the Griffe docstrings from the tests suite on GitHub.

    Returns:
        dict[str, str]: A dictionary mapping the format to the docstrings
    """
    responses: list[str] = []
    for fmt in FORMATS:
        url = URL_TEMPLATE.format(fmt)
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        responses.append(response.text)

    return {
        fmt: [
            extracted_string.value
            for extracted_string in get_triple_quoted_strings(response)
        ]
        for fmt, response in zip(FORMATS, responses, strict=True)
    }


def write_python_docstring_file(
    docstrings_dict: dict[str, list[str]], output_path: Path
) -> None:
    """Generate Python file with docstring lists using AST.

    Args:
        docstrings_dict: Dictionary mapping style names to lists of docstrings
        output_path: Path to output Python file
    """
    assigns: list[ast.Assign] = []
    lineno = 2  # Start after module docstring

    for style, docstrings in docstrings_dict.items():
        assign = ast.Assign(
            targets=[ast.Name(id=f"{style}_docstrings", ctx=ast.Store())],
            value=ast.List(
                elts=[ast.Constant(value=d) for d in docstrings], ctx=ast.Load()
            ),
        )
        assign.lineno = lineno
        assign.col_offset = 0
        assigns.append(assign)
        lineno += (
            len(docstrings) + 2
        )  # Extra lines for list brackets and spacing

    module = ast.Module(
        body=[
            ast.Expr(
                value=ast.Constant(value="AUTOMATICALLY GENERATED FILE."),
                lineno=1,
                col_offset=0,
            ),
            *assigns,
        ],
        type_ignores=[],
    )

    code = ast.unparse(module)
    with output_path.open("w") as f:
        _ = f.write(code)
        # Add a new line at the end of the file
        if not code.endswith("\n"):
            _ = f.write("\n")


def check_docstrings_work() -> None:
    """Check that the docstrings work as expected."""
    from tests.fixtures import griffe_docstrings

    data = {
        "google": griffe_docstrings.google_docstrings,
        "numpy": griffe_docstrings.numpy_docstrings,
        "sphinx": griffe_docstrings.sphinx_docstrings,
    }

    inferred_style: str | None = None
    for style, docstrings in data.items():
        for docstring in docstrings:
            _ = _griffe.models.Docstring(docstring, parser=style).parse()  # type: ignore[arg-type] # pyright: ignore[reportAttributeAccessIssue, reportUnknownVariableType, reportUnknownMemberType]
            if not infer_docstring_style(docstring):
                print("Failed to infer style for:")
                print(docstring)
                continue
            try:
                inferred_style = infer_docstring_style(docstring)
                assert inferred_style == style
            except AssertionError:
                print("This docstring was not parsed correctly:")
                print(docstring)
                print("Inferred style:", inferred_style)
                breakpoint()  # noqa: T100


if __name__ == "__main__":
    docstrings = download_griffe_docstrings()
    write_python_docstring_file(docstrings, FILENAME)
    check_docstrings_work()
