# Developer Guide

A hodgepodge of notes relating to the developer practices of this repository.

## Coding practices

* **Ruff** raises _all_ errors by default. Exceptions need to be made explicit
in [pyproject.toml](pyproject.toml); justifying why we make these exceptions is
useful as well.
* We're using a soft limit of **80 chars per line**, because we like to have two editor windows open on a single screen.

## CI/CD

### General rules

* Please use **pre-commit** (`pre-commit install`) before starting to commit.
* Please use of the `make` commands at your disposal before committing and pushing. We might add these `make` commands

### Through the Makefile

We have a checking and testing suite that you can access from the Makefile, each at two levels:

* Linting/Checking:
    * `check`: goes through a mypy check with some warnings removed (i.e. packages that are not typed), and then a Ruff check.
    * `check-strict`: the same, but without any warnings removed.
* Testing:
    * `test`: goes through a pytest check, but without anything relating to browser automation. Browser automation takes time, and it also [breaks coverage](https://github.com/microsoft/playwright-python/issues/313).
    * `test-all`: runs through all the checks, and calculates coverage.

### Through pre-commit

We also have a few checks through pre-commit, which you can look at [.pre-commit-config.yaml](.pre-commit-config.yaml). Pre-commit runs `pyright` instead of `mypy` because it is significantly faster. But as a rule of thumb, you should run `make check` before committing.

## TODO

- [ ] Figure out how to split dependencies in ≠ buckets (dev etc)
- [ ] Stack PRs
- [ ] Add `make` commands to GitHub Actions
- [ ] CSpell + VSCode config
- [ ] `.env`
