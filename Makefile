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

.PHONY: help setup lint format format-check mypy test-unit test-integration audit check

help: ## List the available targets
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  %-18s %s\n", $$1, $$2}'

setup: ## Create .venv with runtime and dev dependencies from uv.lock
	uv sync --locked

lint: ## Lint with Ruff, security (S) and complexity (C90) rules included
	uv run --locked ruff check .

format: ## Format the code with Ruff
	uv run --locked ruff format .

format-check: ## Fail when the code is not formatted
	uv run --locked ruff format --check .

mypy: ## Type-check the whole repository, tests included
	uv run --locked mypy .

test-unit: ## Run unit tests with coverage, failing under 80 %
	uv run --locked pytest --cov=. -v -m "not integration" tests/ --cov-fail-under=80

test-integration: ## Run integration tests that start main.py in a subprocess
	uv run --locked pytest -v -m integration tests/integration/

# `uv audit` is a preview feature of uv; the flag opts in explicitly and silences the warning.
audit: ## Check runtime and dev dependencies for known vulnerabilities
	uv audit --locked --preview-features audit-command

check: lint format-check mypy test-unit test-integration audit ## Run every quality gate, as CI does
