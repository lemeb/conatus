#####################
# Environment setup #
#####################

SHELL := /bin/bash # Let's ensure consistent shell behavior
.SHELLFLAGS := -e -c
.ONESHELL:  # Ensures all lines in a target are run in the same shell

# Enable parallel execution
MAKEFLAGS += --jobs
.NOTPARALLEL: install install-dev update update-dev  # These targets shouldn't run in parallel

# Variables
VENV := .venv
VENV_BIN := $(VENV)/bin
ACTIVATE_COMMAND := source $(VENV_BIN)/activate
ROOT_DIR := $(shell git rev-parse --show-toplevel)

# Define common tool paths
UV := $(shell which uv)
NPX := $(shell which npx)

# Define directory patterns for cleaning
CLEANUP_PATTERNS := __pycache__/ *.pyc *.pyo *.pyd .coverage htmlcov/ .pytest_cache/

# Default target
.DEFAULT_GOAL := help
.PHONY: help
help:  ## Display this help message
	@printf "Usage: make [target]\n\nTargets:\n"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-30s\033[0m %s\n", $$1, $$2}'

###################
# Tool Validators #
###################

.PHONY: check-npx
check-npx: ## Check that npx is installed. If not, we tell the user to install it.
	@command -v npx >/dev/null 2>&1 || echo "We couldn't find npx. Please install it."

.PHONY: check-uv
check-uv: ## Check that uv is installed. If not, we tell the user to install it.
	@command -v uv >/dev/null 2>&1 || (echo "Installing uv..." && wget -qO- https://astral.sh/uv/install.sh | sh)
	$(eval UV := $(shell command -v uv))

.PHONY: check-venv
check-venv: check-uv ## Ensure virtual environment exists and is up to date
	@if [ ! -d "$(VENV)" ]; then \
        echo "Creating virtual environment..."; \
        $(UV) venv; \
	fi

###################
# Playwright     #
###################

.PHONY: playwright-deps-ubuntu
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

.PHONY: playwright-install
playwright-install: check-venv ## Install Playwright and its dependencies
	@$(ACTIVATE_COMMAND) && \
	playwright install --with-deps || \
	(echo "Playwright installation failed. Automated dependencies only available for Ubuntu." && exit 1)

.PHONY: install
install: check-venv ## Install basic dependencies
	@echo "Installing dependencies..."
	@echo "If you want to install development dependencies, use `make install-dev`"
	@$(UV) sync
	@make playwright-install
	@echo "Installation complete. Run 'source $(VENV_BIN)/activate' to activate the environment"

.PHONY: install-dev
install-dev: check-venv ## Install development dependencies
	@echo "Installing development dependencies..."
	@$(UV) sync --all-groups
	@make playwright-install
	@$(UV) run pre-commit install -t pre-push
	@$(UV) run pre-commit install --install-hooks
	@echo "Installation complete. Run 'source $(VENV_BIN)/activate' to activate the environment"

.PHONY: update
update: check-venv ## Update dependencies
	@$(UV) sync -U
	@echo "Update complete."

.PHONY: update-dev
update-dev: check-venv ## Update all dependencies including dev
	@$(UV) sync -U --all-groups
	@$(UV) run pre-commit install --install-hooks
	@echo "Update complete."

.PHONY: clean
clean: ## Remove generated files
	@echo "Cleaning project..."
	@for pattern in $(CLEANUP_PATTERNS); do \
		find . -name "$$pattern" -type d -exec rm -rf {} + 2>/dev/null || true & \
		find . -name "$$pattern" -type f -delete 2>/dev/null || true & \
	done
	wait

.PHONY: spell-check
spell-check: .npx # Run spell check on all files (experimental)
	npx cspell lint "**/*.py" --quiet --exclude "site/**" --exclude "scratch/**" && \
	npx cspell lint "**/*.md" --quiet --exclude "site/**" --exclude "scratch/**"

.PHONY: check
check: # Run all checks (Mypy then Ruff)
	${ACTIVATE_COMMAND} && \
	ruff check . && \
	ruff format . && \
	mypy --check-untyped-defs --strict . --ignore-missing-imports

.PHONY: ruff-strict
ruff-strict: # Run Ruff with preview rules
	${ACTIVATE_COMMAND} && \
	cp pyproject.toml scratch/pyproject.toml && \
	cat ruff-strict.toml >> scratch/pyproject.toml && \
	ruff check . --preview --config scratch/pyproject.toml
	rm scratch/pyproject.toml

.PHONY: check-strict
check-strict: # Run all checks, but taking into account missing imports and Ruff preview
	${ACTIVATE_COMMAND} && \
	make ruff-strict && \
	mypy --check-untyped-defs --strict .

.PHONY: check-strict-file
check-strict-file: # Run a particularly hard set of checks against a single file
	cp pyproject.toml scratch/pyproject.toml && \
	cat ruff-strict.toml >> scratch/pyproject.toml && \
	uv run ruff check --preview $(FILE) --config scratch/pyproject.toml && \
	uv tool run basedpyright $(FILE) && \
	uv run mypy --strict $(FILE) && \
	rm scratch/pyproject.toml

.PHONY: .check-dotenv
.check-dotenv: # Check that the .env file exists
	@if [ ! -f ".env" ]; then \
		echo "Please create a .env file with the necessary environment variables."; exit 1; fi

.PHONY: test
test: # Run tests, except browser automation and API calls
	${ACTIVATE_COMMAND} && \
	pytest -k "not test_browser"

.PHONY: test-verbose
test-verbose: # Run tests, except browser automation and API calls (verbose)
	${ACTIVATE_COMMAND} && \
	pytest --log-cli-level=2 -k "not test_browser and not test_doc" -s -vv

.PHONY: test-all
test-all: .check-dotenv # Run all tests (needs .env file)
	${ACTIVATE_COMMAND} && \
	coverage run -m pytest --log-cli-level=2 && \
	coverage html

.PHONY: docs
docs:
	make doc

.PHONY: md-check
md-check: .npx # Lints the markdown
	npx prettier --write --prose-wrap always --print-width 80 docs/**/*.md ./*.md && \
	npx markdownlint-cli2 "**/*.md" "#.venv" "#scratch"

.PHONY: doc
doc: .npx # Lints the Markdown, checks the doc coverage, then builds the documentation
	${ACTIVATE_COMMAND} && \
	make md-check && \
	make spell-check && \
	python -m docs.doc_coverage && \
	mkdocs build

.PHONY: doc-serve
doc-serve: # Serves the documentation in a browser; useful when writing doc
	${ACTIVATE_COMMAND} && \
	mkdocs serve

.PHONY: all
all: install-dev check check-strict test-all doc update-dev
