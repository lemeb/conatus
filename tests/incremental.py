# ruff: noqa: T201
import subprocess
import sys
from itertools import chain
from pathlib import Path

import coverage
import pytest

CURRENT_DIR = Path(__file__).parent
GIT_ROOT = Path(__file__).parent.parent


def get_git_changes() -> tuple[list[str], list[str]]:
    """
    Retrieves lists of staged and unstaged files in the git repository.

    Returns:
        tuple[list[str], list[str]]: A tuple containing two lists:
            - First list: staged files
            - Second list: unstaged files
    """
    # Get staged files
    staged = (
        subprocess.run(  # noqa: S603
            ["git", "diff", "--cached", "--name-only"],  # noqa: S607
            capture_output=True,
            text=True,
            check=False,
        )
        .stdout.strip()
        .split("\n")
    )
    staged = [f"{GIT_ROOT}/{f}" for f in staged if f]  # Remove empty strings

    # Get unstaged files
    unstaged = (
        subprocess.run(  # noqa: S603
            [  # noqa: S607
                "git",
                "ls-files",
                "--modified",
                "--others",
                "--exclude-standard",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        .stdout.strip()
        .split("\n")
    )
    unstaged = [
        f"{GIT_ROOT}/{f}" for f in unstaged if f
    ]  # Remove empty strings

    return sorted(staged), sorted(unstaged)


def get_tests_from_git_changes(
    staged: list[str], unstaged: list[str], data: coverage.CoverageData
) -> list[str]:
    all_files = chain(staged, unstaged)
    all_tests: set[str] = set()
    for file in all_files:
        full_file = file
        nested_tests = data.contexts_by_lineno(str(full_file)).values()
        all_tests.update(chain.from_iterable(nested_tests))
    return list(all_tests)


def get_test_pytest_format(tests: list[str]) -> list[str]:
    file_test_mapping: dict[str, list[str]] = {}
    for test in tests:
        if test == "":
            continue
        test_parts = test.split(".")
        test_file_path, test_name = "/".join(test_parts[:-1]), test_parts[-1]
        if test_file_path not in file_test_mapping:
            file_test_mapping[test_file_path] = []
        file_test_mapping[test_file_path].append(test_name)

    test_pytest_format: list[str] = []
    print("Tests to re-run:")
    for test_file_path, test_names in sorted(file_test_mapping.items()):
        print(f"{test_file_path}: {len(test_names)} tests")
        test_pytest_format.extend(
            f"{GIT_ROOT}/{test_file_path}.py::{test_name}"
            for test_name in test_names
        )
    return test_pytest_format


if __name__ == "__main__":
    data = coverage.CoverageData(".coverage")
    data.read()

    staged, unstaged = get_git_changes()
    print("Staged files:")
    for file in staged:
        print(f"- {file}")
    print("Unstaged files:")
    for file in unstaged:
        print(f"- {file}")

    tests = get_tests_from_git_changes(staged, unstaged, data)

    test_pytest_format = get_test_pytest_format(tests)

    cov = coverage.Coverage(data_suffix=True)
    print(len(data.measured_contexts()))

    with cov.collect():
        retcode = pytest.main(test_pytest_format)

    if retcode != 0:
        print("Tests failed, not saving coverage data")
        sys.exit(retcode)

    print("Purging coverage data for files that are not staged")
    # Purge coverage data for files that are not staged
    print(len(data.measured_contexts()))
    data.purge_files([*staged, *unstaged])
    print(len(data.measured_contexts()))
    data.update(cov.get_data())
    print(len(data.measured_contexts()))
    data.write()
    print(len(data.measured_contexts()))

    print("Combining coverage data")
    cov.combine()
    print(len(data.measured_contexts()))
