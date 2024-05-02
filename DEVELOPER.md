# Developer Guide

A hodgepodge of notes relating to the developer practices of this repository.

## CI/CD on your device

We have a checking and testing suite that you can access from the Makefile, each at two levels:

* Linting/Checking:
    * `check`: goes through a Mypy check with some warnings removed (i.e. packages that are not typed), and then a Ruff check.
    * `check-strict`: the same, but wihtout any warnings removed.
* Testing:
    * `test`: goes through a Pytest check, but without anything relating to browser automation. Browser automation takes time, and it also [breaks coverage](https://github.com/microsoft/playwright-python/issues/313).
    * `test-all`: runs through all the checks, and calculate coverage.