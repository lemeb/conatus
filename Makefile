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
	pytest --log-cli-level=2 -k "not test_browser" -s

.PHONY: test-all
test-all: # Run all tests
	coverage run -m pytest --log-cli-level=2
	coverage html

.PHONY: doc
doc:
	mkdocs build

.PHONY: install
install:
	uv pip install .
	pre-commit install
