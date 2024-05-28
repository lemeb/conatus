.PHONY: .pip # Check that pip is installed
.pip:
	@pip -V || echo 'Please install pip: https://pip.pypa.io/en/stable/installing/'

.PHONY: .pipx # Check that pipx is installed
.pipx:
	@pipx --version || echo 'Please install pipx: https://pipx.pypa.io/stable/'

.PHONY: .pre-commit  # Check that pre-commit is installed
.pre-commit:
	@pre-commit -V || echo 'Please install pre-commit: https://pre-commit.com/'

.PHONY: .uv # Check that uv is installed. If not, try to install it via pipx
.uv:
	@uv --version || make .pipx || pipx install uv

.PHONY: .check-venv
.check-venv: # Check that the virtual environment is activated
	@if [ -z "${VIRTUAL_ENV}" ]; then echo "Please activate the virtual environment, through uv venv and then the right command"; exit 1; fi

.PHONY: install
install: .pre-commit .uv .check-venv .pipx .pip # Install all dependencies
	uv pip install .
	pre-commit install --install-hooks

.PHONY: clean
clean: # Remove all generated files
	find . -name "__pycache__" -type d -exec rm -rf {} +
	find . -name "*.pyc" -type f -delete

.PHONY: check
check: # Run all checks (Mypy then Ruff)
	mypy --check-untyped-defs --strict . --ignore-missing-imports
	ruff check .
	ruff format .

.PHONY: check-strict
check-strict: # Run all checks, but taking into account missing imports
	mypy --check-untyped-defs --strict .

.PHONY: test
test: # Run tests, except those relating to browser automation
	export PYTHONPATH=.
	pytest -k "not test_browser"

.PHONY: test-verbose
test-verbose: # Run tests, except those relating to browser automation (verbose)
	export PYTHONPATH=.
	pytest --log-cli-level=2 -k "not test_browser" -s -vv

.PHONY: test-all
test-all: # Run all tests
	coverage run -m pytest --log-cli-level=2
	coverage html

.PHONY: docs
docs:
	make doc

.PHONY: doc
doc:
	python -m docs.doc_coverage
	mkdocs build
