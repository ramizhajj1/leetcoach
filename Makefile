.PHONY: install lint format test check

install:  ## Install the package with dev tools and the git hooks
	python -m pip install -e ".[dev]"
	pre-commit install

lint:  ## Lint, check formatting and type-check
	ruff check .
	ruff format --check .
	mypy

format:  ## Auto-format and apply safe lint fixes
	ruff format .
	ruff check --fix .

test:  ## Run the tool's own tests (not your drills; use `leetcoach test <slug>`)
	pytest

check: lint test  ## Everything CI runs
