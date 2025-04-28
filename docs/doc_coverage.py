"""Docs helper to calculate the coverage of the documentation."""

# mypy: ignore-errors
from __future__ import annotations

import json
import os
import sys
from collections.abc import Sequence  # noqa: TC003
from enum import Enum
from pathlib import Path
from typing import Literal

import mistletoe  # pyright: ignore[reportMissingTypeStubs]
from mistletoe.ast_renderer import (  # pyright: ignore[reportMissingTypeStubs]
    AstRenderer,
)
from pydantic import BaseModel, Field, ValidationError

if sys.version_info >= (3, 11):
    from typing import Self
else:  # pragma: no cover
    from typing_extensions import Self  # pyright: ignore[reportUnreachable]

DEBUG = False

# ──────────────────────────────
# Inline / leaf-level elements
# ──────────────────────────────


class MTRawText(BaseModel):
    """Raw text fragment."""

    type_: Literal["RawText"] = Field("RawText", alias="type")
    content: str

    def get_content(self) -> str:
        """Get the content of the text.

        Returns:
            The content of the text.
        """
        return self.content


class MTEscapeSequence(BaseModel):
    """Escape sequence."""

    type_: Literal["EscapeSequence"] = Field("EscapeSequence", alias="type")
    children: Sequence[MTRawText | Self]

    def get_content(self) -> str:
        """Get the content of the escape sequence.

        Returns:
            The content of the escape sequence.
        """
        return "".join([child.get_content() for child in self.children])


class MTLineBreak(BaseModel):
    """A hard/soft line break."""

    type_: Literal["LineBreak"] = Field("LineBreak", alias="type")
    content: str
    soft: bool

    def get_content(self) -> str:
        """Get the content of the line break.

        Returns:
            The content of the line break.
        """
        return self.content


class MTThematicBreak(BaseModel):
    """A thematic break (horizontal rule)."""

    type_: Literal["ThematicBreak"] = Field("ThematicBreak", alias="type")
    line_number: int

    def get_content(self) -> str:
        """Get the content of the thematic break.

        Returns:
            The content of the thematic break.
        """
        _ = self
        return ""


class MTInlineCode(BaseModel):
    """Inline ``code`` span."""

    type_: Literal["InlineCode"] = Field("InlineCode", alias="type")
    children: Sequence[MTRawText]

    def get_content(self) -> str:
        """Get the content of the inline code.

        Returns:
            The content of the inline code.
        """
        return "".join([child.get_content() for child in self.children])


class MTEmphasis(BaseModel):
    """*Italic / emphasis* span."""

    type_: Literal["Emphasis"] = Field("Emphasis", alias="type")
    children: Sequence[
        MTRawText | MTInlineCode | MTLink | MTLineBreak | MTStrong
    ]

    def get_content(self) -> str:
        """Get the content of the emphasis.

        Returns:
            The content of the emphasis.
        """
        return "".join([child.get_content() for child in self.children])


class MTStrong(BaseModel):
    """**Strong / bold** span."""

    type_: Literal["Strong"] = Field("Strong", alias="type")
    children: Sequence[
        MTRawText | MTInlineCode | MTEmphasis | MTLineBreak | MTLink
    ]

    def get_content(self) -> str:
        """Get the content of the strong.

        Returns:
            The content of the strong.
        """
        return "".join([child.get_content() for child in self.children])


class MTLink(BaseModel):
    """Hyper-link."""

    type_: Literal["Link"] = Field("Link", alias="type")
    target: str
    title: str
    children: Sequence[MTRawText | MTInlineCode | MTEmphasis | MTStrong]

    def get_content(self) -> str:
        """Get the content of the link.

        Returns:
            The content of the link.
        """
        return "".join([child.get_content() for child in self.children])


_ = MTEmphasis.model_rebuild()
_ = MTStrong.model_rebuild()
_ = MTLink.model_rebuild()


class MTImage(BaseModel):
    """Inline image."""

    type_: Literal["Image"] = Field("Image", alias="type")
    src: str
    title: str
    children: Sequence[MTRawText]


# ──────────────────────────────
# Block-level elements
# ──────────────────────────────


class MTParagraph(BaseModel):
    """Paragraph of inline elements."""

    type_: Literal["Paragraph"] = Field("Paragraph", alias="type")
    line_number: int
    children: Sequence[
        MTRawText
        | MTLineBreak
        | MTEmphasis
        | MTStrong
        | MTInlineCode
        | MTLink
        | MTImage
        | MTEscapeSequence
    ]


class MTHeading(BaseModel):
    """ATX heading (#, ## …)."""

    type_: Literal["Heading"] = Field("Heading", alias="type")
    level: int
    line_number: int
    children: Sequence[
        MTRawText
        | MTInlineCode
        | MTEmphasis
        | MTStrong
        | MTLink
        | MTEscapeSequence
    ]

    def get_content(self) -> str:
        """Get the content of the heading.

        Returns:
            The content of the heading.
        """
        return "".join([child.get_content() for child in self.children])


class MTBlockCode(BaseModel):
    """Indented (four-space) or fenced code block (`BlockCode`)."""

    type_: Literal["BlockCode"] = Field("BlockCode", alias="type")
    line_number: int
    language: str
    children: Sequence[MTRawText]


class MTCodeFence(BaseModel):
    """```lang … ``` fenced code block (`CodeFence`)."""

    type_: Literal["CodeFence"] = Field("CodeFence", alias="type")
    line_number: int
    language: str
    children: Sequence[MTRawText]


# ──────────────────────────────
# Lists
# ──────────────────────────────


class MTListItem(BaseModel):
    """Bullet / ordered list item."""

    type_: Literal["ListItem"] = Field("ListItem", alias="type")
    line_number: int
    leader: str  # e.g. '-', '*', '1.'
    indentation: int  # leading spaces
    prepend: int  # spaces after the leader
    loose: bool
    children: Sequence[
        MTParagraph | MTList | MTCodeFence
    ]  # sample AST only shows paragraphs


class MTList(BaseModel):
    """Bullet or ordered list."""

    type_: Literal["List"] = Field("List", alias="type")
    line_number: int
    loose: bool
    start: int | None
    children: Sequence[MTListItem]


_ = MTListItem.model_rebuild()


# ──────────────────────────────
# Tables
# ──────────────────────────────


class MTTableCell(BaseModel):
    """A single table cell."""

    type_: Literal["TableCell"] = Field("TableCell", alias="type")
    line_number: int
    align: str | None
    children: Sequence[
        MTRawText | MTInlineCode | MTLink | MTEmphasis | MTStrong | MTLineBreak
    ]


class MTTableRow(BaseModel):
    """A row inside a table."""

    type_: Literal["TableRow"] = Field("TableRow", alias="type")
    line_number: int
    row_align: Sequence[str | None]
    children: Sequence[MTTableCell]


class MTTable(BaseModel):
    """Complete table."""

    type_: Literal["Table"] = Field("Table", alias="type")
    line_number: int
    column_align: Sequence[str | None]
    header: MTTableRow
    children: Sequence[MTTableRow]


# ──────────────────────────────
# Root document
# ──────────────────────────────


class MTDocument(BaseModel):
    """Full mistletoe AST root."""

    type_: Literal["Document"] = Field("Document", alias="type")
    line_number: int
    footnotes: dict[str, str]
    children: Sequence[
        MTHeading
        | MTParagraph
        | MTBlockCode
        | MTTable
        | MTCodeFence
        | MTList
        | MTThematicBreak
    ]


class SectionStatus(Enum):
    """The status of the section, as indicated by the heading emoji."""

    Valid = 1
    Complete = 2
    Partial = 3
    Empty = 4


class BaseMdHeading(BaseModel):
    """A markdown heading, with its level, line number, and content."""

    level: int
    line_number: int
    content: str


class MdHeadingWithChildren(BaseMdHeading):
    """Same as BaseMdHeading, with children."""

    children: Sequence[BaseMdHeading]


class MdHeadingWithStatus(MdHeadingWithChildren):
    """Same as MdHeadingWithChildren, with a status."""

    status: SectionStatus


class MdHeadingWithScore(MdHeadingWithStatus):
    """Same as MdHeadingWithStatus, with the scores."""

    valid_score: float
    complete_score: float
    partial_score: float


class FileScore(BaseModel):
    """Struct to keep the scores of a file."""

    content: Path
    valid_score: float
    complete_score: float
    partial_score: float


status_map: dict[str, SectionStatus] = {
    "👍": SectionStatus.Valid,
    "✅": SectionStatus.Complete,
    "🚧": SectionStatus.Partial,
    "🪫": SectionStatus.Empty,
}


def get_files(directory: Path) -> list[Path]:
    """Get all the .md files in the docs directory.

    We exclude the API directory, because it's not really
    narrative documentation.

    Args:
    ----
        directory (str): The directory to search for .md files.

    Returns:
    -------
        Sequence[str]: A list of all the .md files in the directory.
    """
    set_files = {
        Path(root) / filename
        for root, _, filenames in os.walk(directory)
        for filename in filenames
        if filename.endswith(".md") and "api" not in root
    }
    return sorted(set_files)


def preprocess_heading(heading: MTHeading) -> BaseMdHeading:
    """Preprocess a heading parsed by mistletoe to simplify its content.

    This also frees the 'children' key.

    Args:
    ----
        heading (dict): A heading parsed by mistletoe. We're not checking if
            the keys are present, as we're assuming they are.

    Returns:
    -------
        BaseMdHeading: A simplified heading.
    """
    return BaseMdHeading(
        level=heading.level,
        line_number=heading.line_number,
        content=heading.get_content().strip(),
    )


def add_children(
    flat_headings_obj: Sequence[BaseMdHeading],
    level: int = 1,
) -> Sequence[MdHeadingWithChildren]:
    """Create (recursively) a list where each heading has its children.

    Args:
    ----
        flat_headings_obj (Sequence[BaseMdHeading]): A list of headings.
        level (int): The level of the recursion. Defaults to 1. Useful for
            printing.

    Returns:
    -------
        Sequence[MdHeadingWithChildren]: A list of headings with their children.
    """
    if len(flat_headings_obj) == 1:
        return [
            MdHeadingWithChildren(
                level=flat_headings_obj[0].level,
                line_number=flat_headings_obj[0].line_number,
                content=flat_headings_obj[0].content,
                children=[],
            ),
        ]

    # Are there multiple headings at this level?
    if len(flat_headings_obj) == 0:
        return []
    this_level = flat_headings_obj[0].level
    indices_for_this_level = [
        i
        for i, heading in enumerate(flat_headings_obj)
        if heading.level == this_level
    ]
    # If there are multiple headings at this level, we need to split them
    if len(indices_for_this_level) > 1:
        headings_tree: list[MdHeadingWithChildren] = []
        ranges_candidates = [*indices_for_this_level, None]
        ranges = [
            (ranges_candidates[i], ranges_candidates[i + 1])
            for i in range(len(ranges_candidates) - 1)
        ]
        for rng in ranges:
            children = add_children(
                flat_headings_obj[rng[0] : rng[1]],
                level + 1,
            )
            headings_tree.extend(children)
        return headings_tree

    # Otherwise, we can just add the children
    children = add_children(flat_headings_obj[1:], level + 1)
    return [
        MdHeadingWithChildren(
            level=flat_headings_obj[0].level,
            line_number=flat_headings_obj[0].line_number,
            content=flat_headings_obj[0].content,
            children=children,
        ),
    ]


def add_status(
    tree: Sequence[MdHeadingWithChildren | BaseMdHeading],
) -> list[MdHeadingWithStatus]:
    """Add the status to each heading in the tree.

    Args:
    ----
        tree (Sequence[MdHeadingWithChildren]): The tree of headings.

    Returns:
    -------
        Sequence[MdHeadingWithStatus]: The tree of headings with the status.

    Raises:
    ------
        ValueError: if no emoji was detected.
    """
    new_tree: list[MdHeadingWithStatus] = []
    for node in tree:
        # We remove any "<!--" markdownlint comment
        node_content_stripped = node.content.split("<!-- m")[0].rstrip()
        try:
            emoji = (
                node_content_stripped.split("<!--")[1]
                .split("-->")[0]
                .rstrip()[-1]
            )
        except IndexError as e:
            print(node_content_stripped)
            msg = "Error while parsing the emoji."
            raise ValueError(msg) from e
        if emoji not in status_map:
            print(node_content_stripped)
            print(
                f"In {file_name} at line {node.line_number}, the heading "
                f"content {node.content} does not end w/ a status emoji.",
            )
            err_msg = "No emoji detected"
            raise ValueError(err_msg)
        new_children: list[MdHeadingWithStatus] = (
            add_status(node.children)
            if isinstance(node, MdHeadingWithChildren)
            else []
        )
        new_node = MdHeadingWithStatus(
            level=node.level,
            line_number=node.line_number,
            content=node.content,
            children=new_children,
            status=status_map[emoji],
        )
        new_tree.append(new_node)

    return new_tree


def calculate_scores(
    tree: Sequence[MdHeadingWithStatus | BaseMdHeading],
) -> Sequence[MdHeadingWithScore]:
    """Calculate the scores for each heading in the tree.

    Args:
    ----
        tree (Sequence[MdHeadingWithStatus]): The tree of headings with status.
        We pass BaseMdHeading for compatibility, but it shouldn't happen.

    Returns:
    -------
        Sequence[MdHeadingWithScore]: The tree of headings with scores.

    Raises:
    ------
        TypeError: if the tree is not of type `MdHeadingWithStatus`.
    """
    new_tree: list[MdHeadingWithScore] = []

    for node in tree:
        if not isinstance(node, MdHeadingWithStatus):
            err = "The tree should be of type MdHeadingWithStatus."
            raise TypeError(err)
        node_valid_score = float(node.status == SectionStatus.Valid)
        node_complete_score = float(
            node.status
            in {
                SectionStatus.Complete,
                SectionStatus.Valid,
            }
        )
        node_partial_score = float(
            node.status
            in {
                SectionStatus.Partial,
                SectionStatus.Complete,
                SectionStatus.Valid,
            }
        )
        new_children: Sequence[MdHeadingWithScore] = []
        if node.children:
            new_children = calculate_scores(node.children)
            node_valid_score = sum(
                (child.valid_score for child in new_children),
            ) / len(new_children)
            node_complete_score = sum(
                (child.complete_score for child in new_children),
            ) / len(new_children)
            node_partial_score = sum(
                (child.partial_score for child in new_children),
            ) / len(new_children)
        new_node = MdHeadingWithScore(
            level=node.level,
            line_number=node.line_number,
            content=node.content,
            children=new_children,
            status=node.status,
            valid_score=node_valid_score,
            complete_score=node_complete_score,
            partial_score=node_partial_score,
        )
        new_tree.append(new_node)

    return new_tree


def print_scores(
    tree: Sequence[MdHeadingWithScore | FileScore | BaseMdHeading],
    file_name: Path | None = None,
    level: int = 0,
) -> None:
    """Print the scores of the headings.

    We print as a table, like:

    +-----------------------------------+-----------+----------+----------+
    | Heading  (Level)                  | Valid (%) | Complete | Partial  |
    +-----------------------------------+-----------+----------+----------+
    | Heading 1 (1)                     | 100       | 100      | 100      |
    |    Subheading (2)                 | 100       | 100      | 100      |
    |    Subheading (2)                 | 100       | 100      | 100      |
    | Heading 2 (1)                     | 100       | 100      | 100      |
    |    Subheading (2)                 | 100       | 100      | 100      |
    +-----------------------------------+-----------+----------+----------+
    | Total                             | 100       | 100      | 100      |
    +-----------------------------------+-----------+----------+----------+

    Args:
    ----
        tree (Sequence[MdHeadingWithScore | FileScore | BaseMdHeading]): The
            tree of headings with scores, or the list of files with scores.
            We allow BaseMdHeading for compatibility, but it shouldn't happen.
        file_name (os.Path | None): The name of the file. Defaults to None.
        level (int): The level of the recursion. Defaults to 0.
    """

    def clean_tree(
        tree: Sequence[MdHeadingWithScore | FileScore | BaseMdHeading],
    ) -> Sequence[MdHeadingWithScore | FileScore]:
        """Remove the BaseMdHeading from the tree.

        Returns:
        -------
            The new tree.

        Raises:
        ------
            TypeError: If a node is not of `MdHeadingScore` or `FileScore`.
        """
        new_tree: list[MdHeadingWithScore | FileScore] = []
        for node in tree:
            if (not isinstance(node, MdHeadingWithScore)) and (
                not isinstance(node, FileScore)
            ):
                err = "All nodes should be MdHeadingWithScore or FileScore."
                raise TypeError(err)
            new_tree.append(node)
        return new_tree

    tree = clean_tree(tree)
    length_col = 43
    if level == 0:
        if file_name:
            print(f"File: {file_name}")
        print(
            f"+{'-' * (length_col)}+-----------+----------+----------+",
        )
        header = "Heading (Level)"
        print(
            f"| {header}{' ' * (length_col - len(header) - 2)} "
            f"| Valid (%) | Complete | Partial  |",
        )
        print(
            f"+{'-' * (length_col)}+-----------+----------+----------+",
        )

    for node in tree:
        # 2 spaces for the padding, 4 for the level ' (X)', 2*L for the level
        char_limit_with_padding = length_col - 2
        char_limit_with_indent = char_limit_with_padding - 2 * level
        node_content = (
            node.content
            if isinstance(node, MdHeadingWithScore)
            # Get the file name after 'docs/'
            else (str(node.content).split("docs/")[-1])
        )
        node_content_w_limit = (
            node_content[: char_limit_with_indent - 3] + "..."
            if len(node_content) >= char_limit_with_indent
            else node_content
        )
        blank_spaces = " " * (2 * level)
        length_blank_spaces = len(blank_spaces)
        length_node_content = len(node_content_w_limit)
        right_blank_length = char_limit_with_padding - (
            length_blank_spaces + length_node_content
        )
        right_blanks = " " * right_blank_length
        content_w_r_blanks = blank_spaces + node_content_w_limit + right_blanks
        print(
            f"| {content_w_r_blanks} | "
            f"{int(node.valid_score * 100):<9} | "
            f"{int(node.complete_score * 100):<8} | "
            f"{int(node.partial_score * 100):<8} |",
        )
        if (
            isinstance(node, MdHeadingWithScore)
            and node.children
            and len(node.children) > 0
        ):
            print_scores(node.children, file_name=file_name, level=level + 1)

    if level == 0:
        print(
            f"+{'-' * (length_col)}+-----------+----------+----------+",
        )
        header = "Total"
        v = int(sum({node.valid_score for node in tree}) / len(tree) * 100)
        c = int(sum({node.complete_score for node in tree}) / len(tree) * 100)
        p = int(sum({node.partial_score for node in tree}) / len(tree) * 100)
        print(
            f"| {header}{' ' * (length_col - 2 - len(header))} | "
            f"{v:<9} | "
            f"{c:<8} | "
            f"{p:<8} |",
        )
        print(
            f"+{'-' * (length_col)}+-----------+----------+----------+",
        )


directory_of_this_file = Path(__file__).parent

md_files = get_files(directory_of_this_file)
file_scores_list: list[FileScore] = []

for file_name in md_files:
    print(f"Processing {file_name}")
    with Path.open(file_name) as file:
        raw = file.read()
    ast = json.loads(  # pyright: ignore[reportAny]
        mistletoe.markdown(  # pyright: ignore[reportUnknownMemberType]
            raw,
            AstRenderer,  # pyright: ignore[reportArgumentType]
        ),
    )
    # If debug, we test the model validation on each step
    if DEBUG:
        try:
            for i in range(len(ast["children"])):  # pyright: ignore[reportAny]
                tmp_ast = {  # pyright: ignore[reportUnknownVariableType]
                    "children": ast["children"][:i],
                    "line_number": 0,
                    "type": "Document",
                    "footnotes": {},
                }
                tmp_ast_new = MTDocument.model_validate(tmp_ast)
        except ValidationError as e:
            print(ast)  # pyright: ignore[reportAny]
            print(e)
    ast_new = MTDocument.model_validate(ast)
    headings_dicts: list[MTHeading] = [
        heading
        for heading in ast_new.children
        if isinstance(heading, MTHeading)
    ]
    flat_headings_obj = list(map(preprocess_heading, headings_dicts))
    headings_tree = add_children(flat_headings_obj)
    headings_tree_w_status = add_status(headings_tree)
    headings_tree_w_score = calculate_scores(headings_tree_w_status)
    # We skip files with no headings
    if len(headings_tree_w_score) == 0:
        continue
    file_scores = FileScore(
        content=file_name,
        valid_score=sum({node.valid_score for node in headings_tree_w_score})
        / len(headings_tree_w_score),
        complete_score=sum(
            {node.complete_score for node in headings_tree_w_score},
        )
        / len(headings_tree_w_score),
        partial_score=sum(
            {node.partial_score for node in headings_tree_w_score},
        )
        / len(headings_tree_w_score),
    )
    file_scores_list.append(file_scores)
    # print_scores(headings_tree_w_score, file_name=file_name) # noqa: ERA001
print_scores(file_scores_list)
