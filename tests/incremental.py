# ruff: noqa: T201, S404, S607, S603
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
        subprocess.run(
            ["git", "diff", "--cached", "--name-only"],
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
        subprocess.run(
            [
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


def get_new_tests(staged: list[str], unstaged: list[str]) -> list[str]:
    all_new_tests: list[str] = []

    for file in [*staged, *unstaged]:
        file_paths = file.split("/")
        file_name = file_paths[-1]
        file_dirs = file_paths[:-1]

        file_is_python = file_name.endswith(".py")
        file_is_test = file_name.startswith("test_")
        file_in_tests_folder = "tests" in file_dirs

        if file_is_python and file_is_test and file_in_tests_folder:
            all_new_tests.append(file)

    print("New tests: (we take whole files)")
    for test in all_new_tests:
        print(f"- file: {test}")

    return all_new_tests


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
        if not test:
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

    new_tests = get_new_tests(staged, unstaged)

    tests = get_tests_from_git_changes(staged, unstaged, data)

    test_pytest_format_list = get_test_pytest_format(tests)

    test_pytest_format_list.extend(new_tests)

    cov = coverage.Coverage(data_suffix=True)
    print(len(data.measured_contexts()))

    with cov.collect():
        return_code = pytest.main(test_pytest_format_list)

    if return_code != 0:
        print("Tests failed, not saving coverage data")
        sys.exit(return_code)

    print("Purging coverage data for files that are not staged")
    # Purge coverage data for files that are not staged
    data.purge_files([*staged, *unstaged])
    data.update(cov.get_data())
    data.write()

    print("Combining coverage data")
    cov.combine()

    print("Generating coverage report")
    return_code = subprocess.run(
        ["uv", "run", "coverage", "html", "--show-contexts"],
        capture_output=True,
        check=True,
    ).returncode

    if return_code != 0:
        print("Failed to generate coverage report")
        sys.exit(return_code)

    print("Opening coverage report")
