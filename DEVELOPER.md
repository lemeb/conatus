# Developer Guide

A hodgepodge of notes relating to the developer practices of this repository.

## Installing

```bash
make install-dev
make update-dev # To update dependencies
make doc # To generate the documentation (lints the Markdown files)
make doc-serve # To serve the documentation in a browser (no linting)
```

## Coding practices

- **Ruff** raises _all_ errors by default. Exceptions need to be made explicit
  in [pyproject.toml](pyproject.toml); justifying why we make these exceptions
  is useful as well.
- We're using a soft limit of **80 chars per line**, because we like to have two
  editor windows open on a single screen.

## CI/CD

### General rules

- Please use **pre-commit** (`pre-commit install`) before starting to commit.
  Normally, this should be automatically installed as part of
  `make install-dev`.
- Please use of the `make` commands at your disposal before committing and
  pushing.

### Through the Makefile

We have a checking and testing suite that you can access from the Makefile, each
at two levels:

- Linting/Checking:
  - `check`: goes through a mypy check with some warnings removed (i.e. packages
    that are not typed), and then a Ruff check.
  - `check-strict`: the same, but without any warnings removed. It also uses
    Ruff's preview rule sets.
  - `doc`: this command nominally builds the docs, but during that process
    ensures that the Markdown files are properly formatted (through `prettier`
    and `markdownlint-cli2`), and that the various references in the files are
    exact (through `mkdocs`/`griffe`). There's also spell checking (through
    `cspell`).
- Testing:
  - `test`: goes through a pytest check, but without anything relating to
    browser automation. Browser automation takes time, and it also
    [breaks coverage](https://github.com/microsoft/playwright-python/issues/313).
  - `test-all`: runs through all the checks, and calculates coverage.

### Through pre-commit

We also have a few checks through pre-commit, which you can look at
[.pre-commit-config.yaml](.pre-commit-config.yaml):

- Hooks at commit time:
  - Pre-commit runs `pyright` instead of `mypy` because it is significantly
    faster. (But as a rule of thumb, you should run `make check` before
    committing.)
  - Some "quality-of-life" hooks (checks for trailing white space, etc.)
  - Another pass of `ruff`.
- Hooks at push time:
  - `make doc`, to check that the markdown files are properly formatted. Since
    this takes more time than `make check` etc, we do less often.

### Through GitHub Actions

- The GitHub Action runs `make check` and `make doc`.

## TODO

- [ ] Figure out how to split dependencies in ≠ buckets (dev etc)
- [ ] Stack PRs
- [ ] Add `make` commands to GitHub Actions
- [ ] CSpell + VSCode config
- [ ] `.env`

## Scratchpad for conventional commits

With normal scopes:

- `feat`: A new feature.
- `fix`: A bug fix
- `refactor`: A code change that neither fixes a bug nor adds a feature
  - Also acceptable: `general` (for general refactors)
- `perf`: A code change that improves performance

With other scopes:

- `test`: Adding missing tests or correcting existing tests
  - Scopes: library-wide (see below), `pytest`, `coverage`, or `test-util`
- `style`: A change that fixes linter errors (style, type-checking...)
  - Scopes: library-wide (see below) or `ruff`, `pyright`, `mypy`, `cspell`
  - Also acceptable: `general` (for general style changes)
  - Note: use `ruff` (or `pyright`, etc.) for general settings, not a
    file-specific change.
- `doc` / `docs`: Documentation only changes
  - Scopes: library-wide (see below) or `doc-util`
- `build`: Changes that affect the build system or external dependencies
  - Scopes: `make`, `uv`
- `ci`: Changes to our CI configuration files and scripts
  - Scopes: `gh`, `pre-commit`

With any or no scope:

- `chore`: Other changes that don't modify the codebase
- `revert`: Reverts a previous commit

Library-wide scopes (one per workspace member under `packages/`, plus the
umbrella):

- `conatus-common` for `packages/conatus_common`
- `conatus-browser` for `packages/conatus_browser`
- `toolslurp` for `packages/toolslurp`
- `conatus-llm` for `packages/conatus_llm`
- `conatus-actions` for `packages/conatus_actions`
- `conatus-core` for `packages/conatus_core`
- `griffe-conatus` for `packages/griffe_conatus`
- `umbrella` for the `conatus` umbrella package (`src/conatus`)
- `members` or `workspace` for changes spanning several members (workspace
  config, lockstep versioning, import-linter contracts, ...)

Other scopes:

- `test-util` for scripts / files related to testing (including pytest config)
- `doc-util` for scripts / files related to the documentation (including
  `mkdocs.yml`)
