#########################################################################
# ENVIRONMENT SETUP
#########################################################################

# Consistent shell behavior
SHELL := $(shell which bash)

# Enable parallel execution and keep going on errors to show all failures
# Use a portable -j value since BSD make doesn't support --jobs without a count.
JOBS ?= $(shell getconf _NPROCESSORS_ONLN 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || nproc 2>/dev/null || echo 4)
MAKEFLAGS += -j$(JOBS) -k
.NOTPARALLEL: install install-all update update-all  # These targets shouldn't run in parallel

# Variables
VENV := .venv
VENV_BIN := $(VENV)/bin
ACTIVATE_COMMAND := source $(VENV_BIN)/activate
ROOT_DIR := $(shell git rev-parse --show-toplevel)
SLUG := conatus_actions
MINIMUM_PYTHON_VERSION := 3.10
LATEST_STABLE_PYTHON_VERSION := $(shell uv python list | grep -E 'cpython-3\.[0-9]+\.[0-9]+[-|\+]' | head -n1 | cut -d'-' -f2 | cut -d'.' -f2)

# Python package includes Playwright
INCLUDES_PLAYWRIGHT := False

# Define common tool paths
UV := uv
NPX := npx --yes
# Pin the npm tool versions: unpinned npx pulls whatever is latest, and
# upstream behavior changes (prettier mangling `[x][object.__call__]`
# reference links, new markdownlint rules like MD060, cspell dictionary
# changes) have broken `make doc` on unchanged files.
PRETTIER := $(NPX) prettier@3.5.3
MDLINT := $(NPX) markdownlint-cli2@0.17.2
CSPELL := $(NPX) cspell@10.0.1

# Define directory patterns for cleaning
CLEANUP_PATTERNS := __pycache__/ *.pyc *.pyo *.pyd .coverage htmlcov/ .pytest_cache/

# Define patterns to exclude from spell checking
SPELLCHECK_EXCLUDE_PATTERNS := site/ scratch/

# Define patterns to exclude from "fast" testing
# Needs to be written in a way that pytest understands
# (e.g. "not test_browser and not test_doc")
PYTEST_EXCLUDE_PATTERNS := ""

# Markdownlint exclude patterns
# These are shell patterns, not markdownlint ones anymore
MDLINT_EXCLUDE_DIRS := ".venv" "scratch" "runs" "node_modules"

# Build the list of Markdown files, excluding symlinks and excluded dirs
MD_FILES := $(shell find . \
	-type d \( $(foreach dir,$(MDLINT_EXCLUDE_DIRS),-name $(dir) -o) -false \) -prune \
	-o -name '*.md' ! -type l -print)

# Default target
.DEFAULT_GOAL := help
.PHONY: help
help: ## Display this help message
	@printf "Usage: make [target]\n\nTargets:\n"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-30s\033[0m %s\n", $$1, $$2}'

#########################################################################
# TOOL VALIDATORS
#########################################################################

.PHONY: check-npx check-uv check-venv
check-npx: ## Check that npx is installed. If not, we tell the user to install it.
	@command -v npx >/dev/null 2>&1 || echo "We couldn't find npx. Please install it."

check-uv: ## Check that uv is installed. If not, we tell the user to install it.
	@if ! command -v uv >/dev/null 2>&1; then \
		echo "Installing uv..."; \
		curl -LsSf https://astral.sh/uv/install.sh | sh; \
	fi

check-venv: check-uv ## Ensure virtual environment exists and is up to date
	@if [ ! -d "$(VENV)" ]; then \
        echo "Creating virtual environment..."; \
        $(UV) venv; \
	fi

#########################################################################
# INSTALLATION
#########################################################################

.PHONY: install install-all update update-all
install: check-venv ## Install basic dependencies
	@echo "Installing dependencies..."
	@echo "If you want to install development dependencies, use `make install-dev`"
	@$(UV) sync
	@make maybe-playwright-install
	@echo "Installation complete. Run 'source $(VENV_BIN)/activate' to activate the environment"

install-all: check-venv ## Install all (including development) dependencies
	@echo "Installing all dependencies..."
	@$(UV) sync --all-extras --all-groups
	@make maybe-playwright-install
	@$(UV) run pre-commit install -t pre-push
	@$(UV) run pre-commit install --install-hooks
	@echo "Installation complete. Run 'source $(VENV_BIN)/activate' to activate the environment"

update: check-venv ## Update dependencies
	@$(UV) sync -U
	@make maybe-playwright-install
	@echo "Update complete."

update-all: check-venv ## Update all (including development) dependencies
	@$(UV) sync -U --all-extras --all-groups
	@make maybe-playwright-install
	@$(UV) run pre-commit install --install-hooks
	@echo "Update complete."

#########################################################################
# CLEANUP
#########################################################################

.PHONY: clean
clean: ## Remove generated files
	@echo "Cleaning project..."
	@for pattern in $(CLEANUP_PATTERNS); do \
		find . -name "$$pattern" -type d -exec rm -rf {} + 2>/dev/null || true & \
		find . -name "$$pattern" -type f -delete 2>/dev/null || true & \
	done
	wait

#########################################################################
# GIT UTILITIES
#########################################################################

.PHONY: git-base git-base-set changed-lines
BASE_BRANCH ?= $(shell gh pr view --json baseRefName -q .baseRefName 2>/dev/null || \
	git config branch.$$(git branch --show-current).base 2>/dev/null || \
	echo "main")

git-base: ## Show the base branch for the current branch (PR > git config > main)
	@echo $(BASE_BRANCH)

git-base-set: ## Set base branch for current branch (use BASE=branch)
	@if [ -z "$(BASE)" ]; then \
		echo "Usage: make git-base-set BASE=<branch>"; \
		exit 1; \
	fi
	@git config branch.$$(git branch --show-current).base $(BASE)
	@echo "Set base branch to '$(BASE)' for '$$(git branch --show-current)'"

changed-lines: ## Show changed line ranges vs base branch (useful for targeted checks)
	@git diff --unified=0 $(BASE_BRANCH)...HEAD | \
		perl -ne 'if(/^diff --git a\/(\S+)/){$$f=$$1} if(/^@@ .*\+(\d+)(?:,(\d+))?/){$$e=$$2//"1"; print "$$f:$$1-".($$1+$$e-1)."\n"}'

#########################################################################
# BASIC CODE QUALITY CHECKS
#########################################################################

.PHONY: ruff-check ruff-format ruff-format-check mypy-check check check-fix
ruff-check: ## Run ruff checks
	@$(UV) run ruff check .

ruff-format: ## Run ruff formatter (modifies files)
	@$(UV) run ruff format .

ruff-format-check: ## Verify ruff formatting without modifying files
	@$(UV) run ruff format --check .

mypy-check: ## Run mypy checks
	@$(UV) run mypy --check-untyped-defs --strict src/$(SLUG) tests/ scripts/ --ignore-missing-imports

check-fix: ## Format code and auto-fix lint errors
	@$(UV) run ruff format .
	@$(UV) run ruff check . --fix

check: ruff-check ruff-format-check mypy-check ## Run code quality checks in parallel (read-only)

#########################################################################
# STRICT CHECKS
#########################################################################

.PHONY: check-strict-file-guard
.PHONY: check-strict-file-ruff check-strict-file-pyright check-strict-file-mypy
.PHONY: check-strict-file check-strict-all
STRICT_CONFIG := scratch/tmp-file-ignore-them/pyproject.toml
FILES ?= $(FILE)

check-strict-file-guard: ## Ensure FILE is provided for strict checks
	@if [ -z "$(strip $(FILES))" ]; then \
		echo "Error: FILES parameter is required (e.g., make check-strict-file FILES=path/to/file)"; \
		exit 1; \
	fi

$(STRICT_CONFIG): pyproject.toml ruff-strict.toml
	@mkdir -p scratch/tmp-file-ignore-them
	@cp pyproject.toml $(STRICT_CONFIG)
	@cat ruff-strict.toml >> $(STRICT_CONFIG)

check-strict-file-ruff: check-strict-file-guard $(STRICT_CONFIG) ## Run ruff on single file
	$(UV) run ruff check --preview $(FILES) --config $(STRICT_CONFIG)

check-strict-file-pyright: check-strict-file-guard $(STRICT_CONFIG) ## Run pyright on single file
	@$(UV) tool run basedpyright $(FILES)

check-strict-file-mypy: check-strict-file-guard $(STRICT_CONFIG) ## Run mypy on single file
	@$(UV) run mypy --strict $(FILES)

check-strict-file: check-strict-file-guard $(STRICT_CONFIG) check-strict-file-ruff check-strict-file-pyright check-strict-file-mypy ## Run strict checks on a single file in parallel
	@rm -f $(STRICT_CONFIG)

check-strict-all: FILES := src/$(SLUG)/ tests/ docs/ scripts/
check-strict-all: check-strict-file-ruff check-strict-file-mypy check-strict-file-pyright ## Run strict checks on all files
	@rm -f $(STRICT_CONFIG)

###############################################################################
# TESTING
###############################################################################

.PHONY: check-dotenv test test-with-coverage test-all test-verbose test-all-versions
check-dotenv: ## Check that the .env file exists
	@if [ ! -f ".env" ]; then \
		echo "Please create a .env file with the necessary environment variables."; exit 1; fi

test: ## Run basic tests
	@$(UV) run pytest -k $(PYTEST_EXCLUDE_PATTERNS)

test-with-coverage: ## Run basic tests with coverage report (no overwrite of test-all)
	@$(UV) run coverage run --data-file .coverage.unit -m pytest -k $(PYTEST_EXCLUDE_PATTERNS)
	@$(UV) run coverage report -m --data-file .coverage.unit
	@rm -f .coverage.unit

test-verbose: ## Run verbose tests
	@$(UV) run pytest --log-cli-level=2 -k $(PYTEST_EXCLUDE_PATTERNS) -s -vv

test-all: check-dotenv ## Run all tests with coverage
	@$(UV) run --all-groups coverage run -m pytest --log-cli-level=2
	@$(UV) run --all-groups coverage html --show-contexts

test-all-versions: check-venv ## Run tests with coverage for all supported Python versions
	@echo "Running tests across Python versions..."
	@MIN_VERSION=$$(echo $(MINIMUM_PYTHON_VERSION) | cut -d'.' -f2); \
	CURRENT_VERSION=$(LATEST_STABLE_PYTHON_VERSION); \
	echo "Testing Python versions from 3.$$MIN_VERSION to 3.$$CURRENT_VERSION"; \
	for version in $$(seq $$MIN_VERSION $$CURRENT_VERSION); do \
		echo "Testing Python 3.$$version..."; \
		$(UV) run --all-groups --python 3.$$version coverage run -p -m pytest --log-cli-level=2 || exit 1; \
	done
	@echo "Combining coverage reports..."
	@$(UV) run coverage combine
	@$(UV) run coverage html --show-contexts
	@echo "Coverage report generated in htmlcov/index.html"

#########################################################################
# SPELL CHECKS
#########################################################################

.PHONY: spell-check-py spell-check-md spell-check
spell-check-py: check-npx ## Run spell check on Python files
	$(CSPELL) lint "**/*.py" \
		--exclude "$(SPELLCHECK_EXCLUDE_PATTERNS)"

spell-check-md: check-npx ## Run spell check on Markdown files
	$(CSPELL) lint "**/*.md" \
		--exclude "$(SPELLCHECK_EXCLUDE_PATTERNS)"

spell-check: spell-check-py spell-check-md ## Run all spell checks in parallel

#########################################################################
# MARKDOWN CHECKS
#########################################################################

.PHONY: prettier-md prettier-md-check markdownlint-md rst-smell-check md-check
prettier-md: check-npx ## Format markdown files
	@$(PRETTIER) --write --prose-wrap always --print-width 80 \
		$(MD_FILES)

prettier-md-check: check-npx ## Check markdown formatting without modifying files
	@$(PRETTIER) --check --prose-wrap always --print-width 80 \
		$(MD_FILES)

markdownlint-md: ## Lint markdown files
	@$(MDLINT) $(MD_FILES)

rst-smell-check: ## Flag RST markup that does not render in Markdown/mkdocstrings
	@$(UV) run python scripts/check_rst_smells.py .

md-check: prettier-md-check markdownlint-md rst-smell-check ## Check markdown formatting, lint, and RST smells in parallel

#########################################################################
# DOCUMENTATION
#########################################################################

.PHONY: doc doc-serve doc-build
doc-build: ## Format markdown, run doc checks, then build
	@$(MAKE) prettier-md
	@$(MAKE) md-check spell-check
	$(UV) run mkdocs build

doc: doc-build ## Build documentation (md-check and spell-check run in parallel first)

doc-serve: ## Serve documentation locally
	@$(UV) run mkdocs serve

#########################################################################
# WORKFLOW AUTOMATION
#########################################################################

.PHONY: go-on-loop
ISSUE ?=
go-on-loop: ## Run /go-on in autonomous loop (use ISSUE=SUN-199)
	@if [ -z "$(ISSUE)" ]; then \
		echo "Usage: make go-on-loop ISSUE=<issue-ref>"; \
		echo "Example: make go-on-loop ISSUE=SUN-199"; \
		exit 1; \
	fi
	$(UV) run python .claude/scripts/go_on_loop.py $(ISSUE)

#########################################################################
# ALL TASKS
#########################################################################

.PHONY: all
all: install-all check check-strict-all test-all doc update-all ## Run all main tasks

#########################################################################
# PLAYWRIGHT
#########################################################################

.PHONY: playwright-deps-ubuntu playwright-install maybe-playwright-install
playwright-deps-ubuntu: ## Install Playwright Ubuntu dependencies
	@echo "Installing Playwright Ubuntu dependencies..."
	@sudo apt-get update
	@sudo apt-get install -y \
        libwoff1 \
        libopus0 \
        libwebpdemux2 \
        libharfbuzz-icu0 \
        libenchant-2-2 \
        libhyphen0 \
        libflite1 \
        libegl1 \
        libglx0 \
        libgudev-1.0-0 \
        libevdev2 \
        libgles2 \
        libx264-dev

playwright-install: check-venv ## Install Playwright and its dependencies
	$(UV) add playwright && \
	$(UV) run playwright install --with-deps || \
		(echo "Playwright installation failed. Automated dependencies only available for Ubuntu." && exit 1)

maybe-playwright-install: ## Install Playwright if needed
	@if [ "$(INCLUDES_PLAYWRIGHT)" = "True" ]; then \
		make playwright-install; \
	fi
