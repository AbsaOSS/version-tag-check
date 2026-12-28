#
# Copyright 2024 ABSA Group Limited
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#

# Quality gates shared by local development and CI (.github/workflows/test.yml).
# Every target runs through uv against uv.lock; `--locked` fails when uv.lock is out of date with pyproject.toml.

.DEFAULT_GOAL := help

.PHONY: help all install lint format format-check security complexity types test test-integration coverage \
	coverage-html audit requirements requirements-check qa

# Prints the runtime dependencies from uv.lock with hashes, in the format of requirements-action.txt.
EXPORT_REQUIREMENTS = uv export --quiet --locked --no-dev --no-emit-project --no-annotate

help: ## List the available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-20s %s\n", $$1, $$2}'

all: install qa ## Install the dependencies and run every quality gate

install: ## Create .venv with runtime and dev dependencies from uv.lock
	uv sync --locked

lint: ## Lint with Ruff, security (S) and complexity (C90) rules included
	uv run --locked ruff check .

# Remaining lint errors must not stop the formatter; `make lint` reports them.
format: ## Apply Ruff fixes, including import sorting, and format the code
	uv run --locked ruff check --fix --exit-zero .
	uv run --locked ruff format .

format-check: ## Fail when the code is not formatted
	uv run --locked ruff format --check .

security: ## Run only the Ruff security rules (S)
	uv run --locked ruff check --select S .

complexity: ## Run only the Ruff complexity rules (C90)
	uv run --locked ruff check --select C90 .

types: ## Type-check the whole repository with mypy, tests included
	uv run --locked mypy .

test: ## Run unit tests without coverage
	uv run --locked pytest -v -m "not integration" tests/

test-integration: ## Run integration tests that start main.py in a subprocess
	uv run --locked pytest -v -m integration tests/integration/

coverage: ## Run unit tests with coverage, failing under 80 %
	uv run --locked pytest --cov=. -v -m "not integration" tests/ --cov-fail-under=80

coverage-html: ## Same as coverage, plus an HTML report in htmlcov
	uv run --locked pytest --cov=. -v -m "not integration" tests/ --cov-fail-under=80 --cov-report=html

# `uv audit` is a preview feature of uv; the flag opts in explicitly and silences the warning.
audit: ## Check runtime and dev dependencies for known vulnerabilities
	uv audit --locked --preview-features audit-command

requirements: ## Regenerate requirements-action.txt from uv.lock
	$(EXPORT_REQUIREMENTS) > requirements-action.txt

requirements-check: ## Fail when requirements-action.txt does not match uv.lock
	@$(EXPORT_REQUIREMENTS) | diff --strip-trailing-cr requirements-action.txt - \
		|| { echo "requirements-action.txt does not match uv.lock, run: make requirements"; exit 1; }

qa: lint format-check types coverage test-integration audit requirements-check ## Run every quality gate, as CI does
