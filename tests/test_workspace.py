"""Lockstep-versioning consistency checks for the uv workspace.

The workspace publishes several dists (the root umbrella plus every member
under ``packages/``) that are versioned in **lockstep**: one shared version
number, bumped together, with every intra-workspace dependency edge pinned
``==<that version>`` (see MIGRATION_PLAN.md §8). ``[tool.uv.sources]``
``workspace = true`` keeps dev resolution on the local checkout, so the pins
only bite for out-of-workspace installs -- which is exactly where they matter:
a published wheel can never silently pick up a sibling from a different
release.

These tests make the scheme self-enforcing: bump one version (or loosen one
pin) without the others and the suite goes red.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import cast

# No stdlib tomllib on py3.10 (the workspace floor), so use the backport.
import tomli

REPO_ROOT = Path(__file__).resolve().parent.parent

#: Matches one PEP 508 requirement string (no URL refs, which the workspace
#: does not use): distribution name, optional extras, then the specifier.
_REQUIREMENT_RE = re.compile(
    r"^\s*(?P<name>[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9])?)"
    r"\s*(?:\[[^\]]*\])?"
    r"\s*(?P<spec>[^;]*)"
)


def _normalize(name: str) -> str:
    """PEP 503-normalize a distribution name.

    Returns:
        The lowercase name with runs of ``-``, ``_``, ``.`` collapsed to ``-``.
    """
    return re.sub(r"[-_.]+", "-", name).lower()


def _pyproject_paths() -> list[Path]:
    """Every workspace pyproject: the root plus each member's.

    Returns:
        The root ``pyproject.toml`` followed by each member's, sorted.
    """
    members = sorted((REPO_ROOT / "packages").glob("*/pyproject.toml"))
    assert members, "no workspace members found under packages/"
    return [REPO_ROOT / "pyproject.toml", *members]


def _load_project_table(path: Path) -> dict[str, object]:
    """Parse a pyproject.toml and return its ``[project]`` table.

    Returns:
        The ``[project]`` table as a dict.
    """
    with path.open("rb") as handle:
        data = cast("dict[str, object]", tomli.load(handle))
    project = data.get("project")
    assert isinstance(project, dict), f"{path}: missing [project] table"
    return cast("dict[str, object]", project)


def _name_and_version(path: Path) -> tuple[str, str]:
    project = _load_project_table(path)
    name = project.get("name")
    version = project.get("version")
    assert isinstance(name, str), f"{path}: missing project.name"
    assert isinstance(version, str), f"{path}: missing project.version"
    return _normalize(name), version


def _requirement_strings(path: Path) -> list[str]:
    """All dependency strings a pyproject declares, from every table.

    Covers ``project.dependencies``, ``project.optional-dependencies``,
    and ``[dependency-groups]`` (whose ``include-group`` dict entries are
    skipped -- they are not requirements).

    Returns:
        Every requirement string found, in declaration order.
    """
    with path.open("rb") as handle:
        data = cast("dict[str, object]", tomli.load(handle))

    collected: list[str] = []

    def _extend(value: object) -> None:
        if isinstance(value, list):
            values = cast("list[object]", value)
            collected.extend(v for v in values if isinstance(v, str))

    project = data.get("project")
    if isinstance(project, dict):
        project_table = cast("dict[str, object]", project)
        _extend(project_table.get("dependencies"))
        optional = project_table.get("optional-dependencies")
        if isinstance(optional, dict):
            for group in cast("dict[str, object]", optional).values():
                _extend(group)

    groups = data.get("dependency-groups")
    if isinstance(groups, dict):
        for group in cast("dict[str, object]", groups).values():
            _extend(group)

    return collected


def _parse_requirement(requirement: str) -> tuple[str, str]:
    """Split a requirement string into (normalized name, specifier).

    Returns:
        A ``(normalized_name, version_specifier)`` tuple.
    """
    match = _REQUIREMENT_RE.match(requirement)
    assert match is not None, f"unparseable requirement: {requirement!r}"
    return _normalize(match.group("name")), match.group("spec").strip()


def test_workspace_versions_are_lockstep() -> None:
    """Root + every member share one single version number."""
    versions = {path: _name_and_version(path)[1] for path in _pyproject_paths()}
    distinct = set(versions.values())
    diverged = {str(path): version for path, version in versions.items()}
    assert len(distinct) == 1, f"workspace versions have diverged: {diverged}"


def test_intra_workspace_deps_are_exact_pins() -> None:
    """Every intra-workspace dependency edge is pinned ``==<version>``."""
    paths = _pyproject_paths()
    names_and_versions = [_name_and_version(path) for path in paths]
    workspace_names = {name for name, _ in names_and_versions}
    shared_version = names_and_versions[0][1]
    expected_pin = f"=={shared_version}"

    edges_seen = 0
    problems: list[str] = []
    for path in paths:
        for requirement in _requirement_strings(path):
            name, spec = _parse_requirement(requirement)
            if name not in workspace_names:
                continue
            edges_seen += 1
            if spec != expected_pin:
                problems.append(
                    f"{path}: {requirement!r} must be pinned {expected_pin!r}"
                )

    assert not problems, "\n".join(problems)
    # Guard against the parser silently matching nothing: the workspace
    # currently has 15+ intra-workspace edges (root -> 6 members + dev
    # griffe_conatus; members -> siblings).
    min_expected_edges = 15
    assert edges_seen >= min_expected_edges, (
        f"only found {edges_seen} intra-workspace dependency edges; "
        "the requirement parser or workspace layout may have changed"
    )
