#!/usr/bin/env python3
"""Flag reStructuredText markup that silently fails to render as Markdown.

Copyright (c) 2026 Léopold Mebazaa.

This project renders docstrings with mkdocstrings and prose with mkdocs, both
of which expect Markdown. RST-isms (Sphinx roles, directives, field lists) are a
common habit that produce broken output instead of an error, so we catch them
here.

Scope:

- Markdown files: prose outside fenced code blocks.
- Python files: docstrings only (parsed via ast), also skipping fenced code
  blocks within them, so ordinary code and comments are never scanned.

Symlinks are skipped and duplicates are collapsed, so a file reachable by more
than one path (e.g. CLAUDE.md -> AGENTS.md) is reported only once.

Escape hatch: put the token "rst-smell-ok" anywhere on a line to skip it.

Usage:

    python3 scripts/check_rst_smells.py [PATH ...]

PATHs may be files or directories (recursed). Defaults to the current directory.
Exits non-zero if any smell is found.
"""

from __future__ import annotations

import ast
import os
import re
import sys
from pathlib import Path
from typing import final

SUPPRESS = "rst-smell-ok"

# Caches, VCS, and build artifacts that legitimately nest at any depth.
EXCLUDE_DIRS_ANYWHERE = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
}

# Generated output dirs with generic names; only skipped at the scan root, so a
# source package legitimately named e.g. "site" deeper in the tree is scanned.
EXCLUDE_DIRS_AT_ROOT = {"scratch", "runs", "site", "htmlcov"}

# A Sphinx role, e.g. :func:`x`, :py:class:`x`, :ref:`x`. Needs the trailing
# backticked target, so plain "ratio 3:4" style text never matches.
ROLE = re.compile(r":[A-Za-z][\w.+-]*(?::[A-Za-z][\w.+-]*)*:`[^`\n]+`")

# An RST directive, e.g. ".. note::" or ".. code-block:: python". Anchored at
# line start (after optional indentation) where directives always sit.
DIRECTIVE = re.compile(r"^\s*\.\.[ \t]+[A-Za-z][\w-]*::")

# A Sphinx field list entry, e.g. ":param x:", ":returns:", ":rtype:". Anchored
# at line start so prose like "see the section: foo" never matches.
FIELD = re.compile(
    r"""^\s*:(?:
        param|parameter|arg|argument|keyword|kwarg|type|returns?|rtype
        |raises?|except|exception|ivar|cvar|vartype|yields?|ytype
    )\b""",
    re.VERBOSE,
)

# An RST hyperlink, e.g. `text <https://example.com>`_.
RST_LINK = re.compile(r"`[^`\n]+ <[^`>\n]+>`_")

# A double-backtick span whose contents hold no backtick. In RST this is an
# inline literal; in Markdown a single backtick is what's wanted. The legit
# Markdown use of double backticks (wrapping content that itself contains a
# backtick, like ``[`f`][mod.f]``) keeps an inner backtick and is skipped.
DOUBLE_BACKTICK = re.compile(r"``[^`\n]+``")

# Strip inline code spans before applying the line-anchored rules, so prose that
# documents `:returns:` inside backticks is not flagged.
CODE_SPAN = re.compile(r"``[^`\n]*``|`[^`\n]*`")

FENCE = re.compile(r"^\s*(```|~~~)")


@final
class Finding:
    """A single detected RST smell, with its location and suggestion."""

    def __init__(self, path: Path, line: int, code: str, message: str) -> None:
        """Store the location and description of a finding.

        Args:
            path: File the smell was found in.
            line: 1-based line number.
            code: Short rule identifier.
            message: Human-readable description and suggested fix.
        """
        self.path = path
        self.line = line
        self.code = code
        self.message = message


def format_finding(finding: Finding) -> str:
    """Render a finding as a clickable "path:line: CODE message" string.

    Args:
        finding: The finding to format.

    Returns:
        The formatted finding line.
    """
    return f"{finding.path}:{finding.line}: {finding.code} {finding.message}"


def check_text_line(path: Path, lineno: int, line: str) -> list[Finding]:
    """Apply every RST-smell rule to a single line of text.

    Args:
        path: File the line belongs to (for reporting).
        lineno: 1-based line number (for reporting).
        line: The raw line content.

    Returns:
        A list of findings for this line (empty if clean).
    """
    if SUPPRESS in line:
        return []

    findings: list[Finding] = []

    if ROLE.search(line):
        findings.append(
            Finding(
                path, lineno, "RST001", "Sphinx role; use [`x`][mod.x] instead"
            )
        )
    if RST_LINK.search(line):
        findings.append(
            Finding(path, lineno, "RST002", "RST link; use [text](url) instead")
        )
    if DOUBLE_BACKTICK.search(line):
        findings.append(
            Finding(
                path,
                lineno,
                "RST003",
                "double backticks; use a single `backtick`",
            )
        )

    stripped = CODE_SPAN.sub(" ", line)
    if DIRECTIVE.search(stripped):
        findings.append(
            Finding(
                path,
                lineno,
                "RST004",
                "RST directive does not render in Markdown",
            )
        )
    if FIELD.search(stripped):
        findings.append(
            Finding(
                path,
                lineno,
                "RST005",
                "Sphinx field list; use Google-style Args:/Returns:/Raises:",
            )
        )
    return findings


def check_lines(
    path: Path, lines: list[str], start_lineno: int = 1
) -> list[Finding]:
    """Scan a block of text, skipping fenced code blocks.

    Args:
        path: File the lines belong to (for reporting).
        lines: The text to scan, one entry per line.
        start_lineno: 1-based file line number of `lines[0]` (for reporting).

    Returns:
        A list of findings (empty if clean).
    """
    findings: list[Finding] = []
    fence_char: str | None = None  # delimiter of the open fence, or None
    for offset, line in enumerate(lines):
        match = FENCE.match(line)
        if match:
            char = match.group(1)[0]
            if fence_char is None:
                fence_char = char  # open a fence
                continue
            if char == fence_char:
                fence_char = None  # a same-delimiter fence closes it
                continue
            # A different delimiter inside a block is just fenced content.
        if fence_char is not None:
            continue
        findings.extend(check_text_line(path, start_lineno + offset, line))
    return findings


def read_lines(path: Path) -> list[str] | None:
    """Read a file's lines as UTF-8.

    Args:
        path: The file to read.

    Returns:
        The lines, or None if the file is not valid UTF-8.
    """
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except (UnicodeDecodeError, OSError):
        return None


def check_markdown(path: Path) -> list[Finding]:
    """Scan a Markdown file, ignoring fenced code blocks.

    Args:
        path: The Markdown file to scan.

    Returns:
        A list of findings (empty if clean or unreadable).
    """
    lines = read_lines(path)
    if lines is None:
        return []
    return check_lines(path, lines)


def check_python(path: Path) -> list[Finding]:
    """Scan only the docstrings of a Python file.

    Args:
        path: The Python file to scan.

    Returns:
        A list of findings (empty if clean, unreadable, or unparseable).
    """
    lines = read_lines(path)
    if lines is None:
        return []
    try:
        tree = ast.parse("\n".join(lines))
    except SyntaxError:
        return []

    findings: list[Finding] = []
    for node in ast.walk(tree):
        if not isinstance(
            node,
            (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef),
        ):
            continue
        body = node.body
        if not body:
            continue
        first = body[0]
        if not (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            continue
        start = first.value.lineno
        end = getattr(first.value, "end_lineno", start) or start
        findings.extend(check_lines(path, lines[start - 1 : end], start))
    return findings


def iter_files(paths: list[str]) -> list[Path]:
    """Expand the given paths into a sorted, deduplicated list of .md/.py files.

    Directories are walked without following symlinks; symlinked files are
    skipped and files reachable by more than one path are collapsed to one.

    Args:
        paths: Files or directories to scan. Directories are recursed.

    Returns:
        The matching files, with excluded directories and symlinks pruned.
    """
    found: dict[Path, Path] = {}

    def add(path: Path) -> None:
        if path.suffix not in {".md", ".py"} or path.is_symlink():
            return
        try:
            real = path.resolve()
        except OSError:
            real = path
        _ = found.setdefault(real, path)

    for raw in paths:
        root = Path(raw)
        if root.is_file():
            add(root)
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            at_root = Path(dirpath) == root
            dirnames[:] = [
                d
                for d in dirnames
                if d not in EXCLUDE_DIRS_ANYWHERE
                and not (at_root and d in EXCLUDE_DIRS_AT_ROOT)
                and not Path(dirpath, d).is_symlink()
            ]
            for filename in filenames:
                add(Path(dirpath, filename))
    return sorted(found.values())


def main(argv: list[str]) -> int:
    """Run the checker over the given paths.

    Args:
        argv: Command-line paths (files or directories); defaults to ".".

    Returns:
        Process exit code: 1 if any smell was found, otherwise 0.
    """
    paths = argv or ["."]
    findings: list[Finding] = []
    for path in iter_files(paths):
        if path.suffix == ".md":
            findings.extend(check_markdown(path))
        else:
            findings.extend(check_python(path))

    if findings:
        for finding in findings:
            print(format_finding(finding))  # noqa: T201
        count = len(findings)
        plural = "" if count == 1 else "s"
        hint = f"Add '{SUPPRESS}' to a line to silence a false positive."
        print(  # noqa: T201
            f"\n{count} RST smell{plural} found. {hint}",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
