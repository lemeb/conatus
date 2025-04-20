"""Docs helper to calculate the coverage of the documentation."""
# mypy: ignore-errors

import json
import os
from collections.abc import Sequence
from enum import Enum
from pathlib import Path
from typing import Any

import mistletoe
from mistletoe.ast_renderer import AstRenderer
from pydantic import BaseModel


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


def get_files(directory: Path) -> set[Path]:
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
    return {
        Path(root) / filename
        for root, _, filenames in os.walk(directory)
        for filename in filenames
        if filename.endswith(".md") and "api" not in root
    }


def preprocess_heading(heading: dict[str, Any]) -> BaseMdHeading:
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
    heading["content"] = "".join(
        [
            (
                child["content"]
                if "content" in child
                else "".join(
                    [sub_child["content"] for sub_child in child["children"]],
                )
            )
            for child in heading["children"]
        ],
    ).strip()
    heading["children"] = None
    return BaseMdHeading(**heading)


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

    def recurse_print(string: str) -> None:
        """Print a string with the level of the recursion."""
        print("  " * level + string)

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
) -> Sequence[MdHeadingWithStatus]:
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
    new_tree = []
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
        new_children = (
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
    new_tree = []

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
        new_tree = []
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


def process_heading(heading: dict[str, Any]) -> BaseMdHeading:
    """Convert a heading parsed by mistletoe to a MdHeading object.

    Returns:
    -------
        The heading with the level, the line number, and the heading content.

    Raises:
    ------
        ValueError: if no emoji is detected.
    """
    emoji = heading["content"][-1]
    if emoji not in status_map:
        print(
            f"In {file_name} at line {heading['line_number']}, the heading "
            f"content {heading['content']} does not end w/ a status emoji.",
        )
        err_msg = "No emoji detected"
        raise ValueError(err_msg)
    heading["status"] = status_map[emoji]
    return BaseMdHeading(
        level=heading["level"],
        line_number=heading["line_number"],
        content=heading["content"],
    )


directory_of_this_file = Path(__file__).parent

md_files = get_files(directory_of_this_file)
file_scores_list = []
for file_name in md_files:
    with Path.open(file_name) as file:
        raw = file.read()
    ast = json.loads(
        mistletoe.markdown(  # pyright: ignore[reportUnknownMemberType]
            raw,
            AstRenderer,  # pyright: ignore[reportArgumentType]
        ),
    )
    headings_dicts = filter(lambda c: c["type"] == "Heading", ast["children"])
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
