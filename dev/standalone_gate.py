"""Standalone-install gate for the workspace member packages.

Nothing in the ordinary gates checks that member wheels install and
import *outside* the workspace: inside the workspace, ``tool.uv.sources``
always pins siblings to the local checkout, which is exactly what let a
member dist name silently collide with an unrelated PyPI project (the
original ``toolforge`` incident).

This script closes that hole. For every member under ``packages/``:

1. ``uv build --wheel`` the member into one shared scratch ``dist/``
   directory (a temp dir, never the repo's ``dist/``).
2. Create a fresh venv, then ``uv pip install --find-links <dist>
   <member>``. PyPI stays enabled so third-party dependencies resolve
   normally -- the point is to reproduce a real user install.
3. ``python -c "import <module>"`` inside that venv.
4. Verify provenance: every installed distribution that shares a name
   with a workspace member must be byte-identical (``METADATA`` hash) to
   the locally built wheel. A sibling resolved from PyPI instead of the
   local wheel fails the gate loudly.

Run it from the repo root::

    make standalone-gate            # or: uv run python dev/standalone_gate.py
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import TypeGuard, cast

import tomllib

REPO_ROOT = Path(__file__).resolve().parent.parent
PACKAGES_DIR = REPO_ROOT / "packages"

#: Executed inside each scratch venv. Prints, as JSON, the sha256 of the
#: installed ``METADATA`` file for every distribution named in argv[1]
#: that is present in the venv (missing ones are simply omitted).
_VENV_PROVENANCE_SNIPPET = """
import hashlib, importlib.metadata, json, sys

hashes = {}
for name in json.loads(sys.argv[1]):
    try:
        dist = importlib.metadata.distribution(name)
    except importlib.metadata.PackageNotFoundError:
        continue
    text = dist.read_text("METADATA")
    if text is None:
        hashes[name] = None
        continue
    normalized = text.replace("\\r\\n", "\\n")
    hashes[name] = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
print(json.dumps(hashes))
"""


class GateError(RuntimeError):
    """A gate step failed."""


@dataclass(frozen=True)
class Member:
    """One workspace member package."""

    dist_name: str
    """Distribution name from ``[project].name`` (e.g. ``griffe-conatus``)."""

    module_name: str
    """Importable top-level module (e.g. ``griffe_conatus``)."""

    path: Path
    """Directory containing the member's ``pyproject.toml``."""


def _normalize(name: str) -> str:
    """Normalize a distribution name to its wheel/module spelling."""
    return name.lower().replace("-", "_").replace(".", "_")


def _is_str_dict(value: object) -> TypeGuard[dict[str, object]]:
    """Narrow *value* to a string-keyed dict (TOML tables always are)."""
    return isinstance(value, dict)


def _nested_str(data: dict[str, object], *keys: str) -> str | None:
    """Return the string at ``data[keys[0]]...[keys[-1]]``, if present."""
    node: object = data
    for key in keys:
        if not _is_str_dict(node):
            return None
        node = node.get(key)
    return node if isinstance(node, str) else None


def discover_members() -> list[Member]:
    """Discover all member packages under ``packages/``."""
    members: list[Member] = []
    for pyproject in sorted(PACKAGES_DIR.glob("*/pyproject.toml")):
        with pyproject.open("rb") as handle:
            data = cast("dict[str, object]", tomllib.load(handle))
        dist_name = _nested_str(data, "project", "name")
        if dist_name is None:
            message = f"{pyproject}: missing [project].name"
            raise GateError(message)
        module_name = _nested_str(
            data, "tool", "uv", "build-backend", "module-name"
        ) or _normalize(dist_name)
        members.append(
            Member(
                dist_name=dist_name,
                module_name=module_name,
                path=pyproject.parent,
            )
        )
    if not members:
        message = f"no member packages found under {PACKAGES_DIR}"
        raise GateError(message)
    return members


def _run(cmd: list[str], step: str) -> str:
    """Run *cmd*, returning stdout; raise :class:`GateError` on failure."""
    result = subprocess.run(
        cmd,
        cwd=REPO_ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        message = (
            f"{step}: command failed ({' '.join(cmd)})\n"
            f"--- stdout ---\n{result.stdout}\n"
            f"--- stderr ---\n{result.stderr}"
        )
        raise GateError(message)
    return result.stdout


def build_wheels(members: list[Member], dist_dir: Path) -> dict[str, Path]:
    """Build every member wheel into *dist_dir*; map dist name -> wheel."""
    wheels: dict[str, Path] = {}
    for member in members:
        _ = _run(
            [
                "uv",
                "build",
                "--wheel",
                "--out-dir",
                str(dist_dir),
                str(member.path),
            ],
            step=f"build {member.dist_name}",
        )
        prefix = f"{_normalize(member.dist_name)}-"
        matches = [
            wheel
            for wheel in dist_dir.glob("*.whl")
            if wheel.name.startswith(prefix)
        ]
        if len(matches) != 1:
            message = (
                f"build {member.dist_name}: expected exactly one wheel "
                f"matching {prefix}*.whl in {dist_dir}, found "
                f"{[wheel.name for wheel in matches]}"
            )
            raise GateError(message)
        wheels[member.dist_name] = matches[0]
    return wheels


def wheel_metadata_hash(wheel: Path) -> str:
    """Return the sha256 of the wheel's ``*.dist-info/METADATA`` file."""
    with zipfile.ZipFile(wheel) as archive:
        candidates = [
            name
            for name in archive.namelist()
            if name.endswith(".dist-info/METADATA")
        ]
        if len(candidates) != 1:
            message = (
                f"{wheel.name}: expected exactly one dist-info/METADATA, "
                f"found {candidates}"
            )
            raise GateError(message)
        raw = archive.read(candidates[0])
    normalized = raw.decode("utf-8").replace("\r\n", "\n")
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def check_member(
    member: Member,
    dist_dir: Path,
    expected_hashes: dict[str, str],
    scratch: Path,
) -> None:
    """Install *member* into a fresh venv and verify import + provenance."""
    venv_dir = scratch / f"venv_{_normalize(member.dist_name)}"
    _ = _run(
        ["uv", "venv", str(venv_dir)],
        step=f"{member.dist_name}: create venv",
    )
    python = venv_dir / "bin" / "python"
    _ = _run(
        [
            "uv",
            "pip",
            "install",
            "--python",
            str(python),
            "--find-links",
            str(dist_dir),
            member.dist_name,
        ],
        step=f"{member.dist_name}: install",
    )
    _ = _run(
        [str(python), "-c", f"import {member.module_name}"],
        step=f"{member.dist_name}: import {member.module_name}",
    )
    stdout = _run(
        [
            str(python),
            "-c",
            _VENV_PROVENANCE_SNIPPET,
            json.dumps(sorted(expected_hashes)),
        ],
        step=f"{member.dist_name}: provenance scan",
    )
    installed_hashes = cast("dict[str, str | None]", json.loads(stdout))
    if member.dist_name not in installed_hashes:
        message = f"{member.dist_name}: not found in its own venv after install"
        raise GateError(message)
    impostors = [
        name
        for name, digest in installed_hashes.items()
        if digest != expected_hashes[name]
    ]
    if impostors:
        message = (
            f"{member.dist_name}: sibling(s) {impostors} were installed "
            f"from PyPI (or another index) instead of the local wheels in "
            f"{dist_dir} -- dist-name collision or resolution bug"
        )
        raise GateError(message)


def main() -> int:
    """Run the standalone-install gate; return a process exit code."""
    members = discover_members()
    print(
        f"standalone-gate: checking {[member.dist_name for member in members]}"
    )
    with tempfile.TemporaryDirectory(prefix="standalone-gate-") as tmp:
        scratch = Path(tmp)
        dist_dir = scratch / "dist"
        dist_dir.mkdir()
        wheels = build_wheels(members, dist_dir)
        expected_hashes = {
            dist_name: wheel_metadata_hash(wheel)
            for dist_name, wheel in wheels.items()
        }
        for member in members:
            check_member(member, dist_dir, expected_hashes, scratch)
            print(
                f"standalone-gate: {member.dist_name} OK "
                f"(fresh venv, import {member.module_name}, local wheels)"
            )
    print("standalone-gate: PASS")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except GateError as error:
        print(f"standalone-gate: FAIL\n{error}", file=sys.stderr)
        sys.exit(1)
