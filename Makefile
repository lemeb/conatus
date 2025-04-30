#####################
# Environment setup #
#####################

# Consistent shell behavior
SHELL := $(shell which bash)

# Enable parallel execution
MAKEFLAGS += --jobs
.NOTPARALLEL: install install-dev update update-dev  # These targets shouldn't run in parallel

# Variables
VENV := .venv
VENV_BIN := $(VENV)/bin
ACTIVATE_COMMAND := source $(VENV_BIN)/activate
ROOT_DIR := $(shell git rev-parse --show-toplevel)

# Define common tool paths
UV := uv
NPX := npx --yes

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
check-uv:
	@if ! command -v uv >/dev/null 2>&1; then \
		echo "Installing uv..."; \
		curl -LsSf https://astral.sh/uv/install.sh | sh; \
	fi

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

###################
# Quality Checks  #
###################

.PHONY: spell-check-py spell-check-md
spell-check-py: check-npx ## Run spell check on Python files
	@$(NPX) cspell lint "**/*.py" \
		--exclude "site/**" --exclude "scratch/**" --exclude "runs/**"

spell-check-md: check-npx ## Run spell check on Markdown files
	@$(NPX) cspell lint "**/*.md" \
		--exclude "site/**" --exclude "scratch/**" --exclude "runs/**"

.PHONY: spell-check
spell-check: spell-check-py spell-check-md ## Run all spell checks in parallel

.PHONY: ruff-check ruff-format mypy-check
ruff-check: ## Run ruff checks
	@$(ACTIVATE_COMMAND) && ruff check .

ruff-format: ## Run ruff formatter
	@$(ACTIVATE_COMMAND) && ruff format .

mypy-check: ## Run mypy checks
	@$(ACTIVATE_COMMAND) && mypy --check-untyped-defs --strict conatus/ tests/ --ignore-missing-imports

.PHONY: check
check: ruff-check ruff-format mypy-check ## Run basic code quality checks in parallel

.PHONY: check-strict
check-strict: ## Run enhanced code quality checks
	make ruff-strict & \
	mypy --check-untyped-defs --strict . & \
	wait

.PHONY: check-strict-file-prep check-strict-file-ruff check-strict-file-pyright check-strict-file-mypy
check-strict-file-prep: ## Prepare config for strict file check
	@if [ -z "$(FILE)" ]; then \
		echo "Error: FILE parameter is required (e.g., make check-strict-file FILE=path/to/file)"; \
		exit 1; \
	fi
	@mkdir -p scratch
	@cp pyproject.toml scratch/pyproject.toml
	@cat ruff-strict.toml >> scratch/pyproject.toml

check-strict-file-ruff: check-strict-file-prep ## Run ruff on single file
	$(UV) run ruff check --preview $(FILE) --config scratch/pyproject.toml

check-strict-file-pyright: check-strict-file-prep ## Run pyright on single file
	@$(UV) tool run basedpyright $(FILE)

check-strict-file-mypy: check-strict-file-prep ## Run mypy on single file
	@$(UV) run mypy --strict $(FILE)

.PHONY: check-strict-file
check-strict-file: check-strict-file-prep ## Run strict checks on a single file in parallel
	@$(MAKE) -k -j3 check-strict-file-ruff check-strict-file-pyright check-strict-file-mypy
	@rm scratch/pyproject.toml

.PHONY: check-strict-all
check-strict-all: ## Run strict checks on all files
	$(eval FILE := "conatus/ tests/ docs/")
	@$(MAKE) check-strict-file-prep FILE=$(FILE)
	@$(MAKE) -j3 -k check-strict-file-ruff FILE=$(FILE) check-strict-file-mypy check-strict-file-pyright FILE=$(FILE)
	@rm scratch/pyproject.toml

###################
# Testing        #
###################

.PHONY: check-dotenv
check-dotenv: ## Check that the .env file exists
	@if [ ! -f ".env" ]; then \
		echo "Please create a .env file with the necessary environment variables."; exit 1; fi

.PHONY: test
test: ## Run basic tests
	@$(UV) run pytest -k "not test_browser"

.PHONY: test-verbose
test-verbose: ## Run verbose tests
	@$(UV) run pytest --log-cli-level=2 -k "not test_browser and not test_doc" -s -vv

.PHONY: test-all
test-all: check-dotenv ## Run all tests with coverage
	@$(UV) run --all-groups coverage run -m pytest --log-cli-level=2
	@$(UV) run --all-groups coverage html --show-contexts

.PHONY: test-all-versions
test-all-versions: check-dotenv ## Run all tests with coverage for all supported Python versions
	@$(UV) run --all-groups --python 3.10 coverage run -p -m pytest --log-cli-level=2
	@$(UV) run --all-groups --python 3.11 coverage run -p -m pytest --log-cli-level=2
	@$(UV) run --all-groups --python 3.12 coverage run -p -m pytest --log-cli-level=2
	@$(UV) run --all-groups --python 3.13 coverage run -p -m pytest --log-cli-level=2
	@$(UV) run coverage combine
	@$(UV) run coverage html --show-contexts


###################
# Documentation  #
###################

.PHONY: prettier-md markdownlint-md
prettier-md: check-npx ## Format markdown files
	@$(NPX) prettier --write --prose-wrap always --print-width 80 docs/**/*.md ./*.md

markdownlint-md: check-npx ## Lint markdown files
	@$(NPX) markdownlint-cli2 "**/*.md" "#.venv" "#scratch" "#runs"

.PHONY: md-check
md-check: prettier-md markdownlint-md ## Check markdown files in parallel

.PHONY: doc
doc: check-npx ## Build documentation
	make md-check & \
	make spell-check & \
	wait && \
	$(UV) run python -m docs.doc_coverage && \
	$(UV) run mkdocs build

.PHONY: doc-serve
doc-serve: ## Serve documentation locally
	@$(UV) run mkdocs serve

.PHONY: all
all: install-dev check check-strict test-all doc update-dev ## Run all main tasks
