# Developer Guide

A hodgepodge of notes relating to the developer practices of this repository.

## CI/CD

### General rules

* **Ruff** raises _all_ errors by default.
* Please use **pre-commit** (`pre-commit install`) before committing.
* We're using a soft limit of **80 chars per line**, because we like to have two editor windows open on a single screen.

### Through the Makefile

We have a checking and testing suite that you can access from the Makefile, each at two levels:

* Linting/Checking:
    * `check`: goes through a Mypy check with some warnings removed (i.e. packages that are not typed), and then a Ruff check.
    * `check-strict`: the same, but wihtout any warnings removed.
* Testing:
    * `test`: goes through a Pytest check, but without anything relating to browser automation. Browser automation takes time, and it also [breaks coverage](https://github.com/microsoft/playwright-python/issues/313).
    * `test-all`: runs through all the checks, and calculate coverage.

### Through pre-commit

We also have a few checks through pre-commit, which you can look at [.pre-commit-config.yaml](.pre-commit-config.yaml). Pre-commit runs `pyright` instead of `mypy` because it is significantly faster. But as a rule of thumb, you should run `make check` before committing.

## TODO

[ ] Figure out how to split dependencies in ≠ buckets (dev etc)
