# Version Tag Checker Developer Guide

- [Project Setup](#project-setup)
- [Quality Gates with Make](#quality-gates-with-make)
- [Run Scripts Locally](#run-scripts-locally)
- [Lint and Format with Ruff](#lint-and-format-with-ruff)
- [Run mypy Tool Locally](#run-mypy-tool-locally)
- [Run Unit Tests with Pytest](#run-unit-tests-with-pytest)
- [Run Integration Tests with Pytest](#run-integration-tests-with-pytest)
- [Code Coverage with pytest-cov](#code-coverage-with-pytest-cov)
- [Audit Dependencies with uv](#audit-dependencies-with-uv)
- [Manage Dependencies](#manage-dependencies)
- [Releasing](#releasing)
- [Development Flow with GitHub Copilot](#development-flow-with-github-copilot)

## Project Setup

The project uses [uv](https://docs.astral.sh/uv/) for the Python environment and dependencies, and GNU Make to run the quality gates.

### Prepare the Environment

- Python 3.11 or later: `python3 --version`
- uv 0.12 or later: `uv --version`, see the [uv installation guide](https://docs.astral.sh/uv/getting-started/installation/)
- GNU Make: `make --version`. On Windows, run the commands from Git Bash or WSL.

### Set Up Python Environment

```shell
make install
```

`make install` runs `uv sync --locked`. It creates `.venv` and installs the runtime and dev dependencies pinned in `uv.lock`.
You don't need to activate the environment: every Make target runs its tool through `uv run`.
To call a tool yourself, prefix it with `uv run`, e.g. `uv run pytest tests/unit/test_version.py`.

---
## Quality Gates with Make

The `Makefile` holds every quality gate. CI (`.github/workflows/test.yml`) runs the same targets, one per job,
so a passing `make qa` means the quality gates pass there too.

| Target                    | What it runs                                                               | CI job                    |
|---------------------------|----------------------------------------------------------------------------|---------------------------|
| `make all`                | `make install`, then `make qa`                                             | -                         |
| `make install`            | `uv sync --locked`                                                         | -                         |
| `make lint`               | Ruff lint, security (`S`) and complexity (`C90`) rules included            | Ruff Lint                 |
| `make security`           | Only the Ruff security rules (`S`)                                         | part of Ruff Lint         |
| `make complexity`         | Only the Ruff complexity rules (`C90`)                                     | part of Ruff Lint         |
| `make format`             | Ruff fixes, import sorting included, and the formatter; rewrites the files | -                         |
| `make format-check`       | Ruff formatter in check mode                                               | Ruff Format Check         |
| `make types`              | mypy over the whole repository, tests included                             | Mypy Type Check           |
| `make test`               | Unit tests without coverage                                                | -                         |
| `make coverage`           | Unit tests with coverage, failing under 80 %                               | Unit Tests                |
| `make coverage-html`      | Same as `make coverage`, plus an HTML report                               | -                         |
| `make test-integration`   | Integration tests                                                          | Integration Tests         |
| `make audit`              | `uv audit` of the runtime and dev dependencies                             | Dependency Audit          |
| `make requirements`       | Regenerates `requirements-action.txt` from `uv.lock`                       | -                         |
| `make requirements-check` | Compares `requirements-action.txt` with `uv.lock`                          | Action Requirements Check |
| `make qa`                 | Every quality gate, as CI does                                             | -                         |

CI runs the unit and integration tests on Python 3.11, the lowest supported version, and on 3.13.
The `Action Test` job has no Make target: it runs the action itself against this repository's tags.

Run `make` or `make help` to list the targets.

Every target passes `--locked`, so it fails when `uv.lock` does not match `pyproject.toml`.
Run `uv lock` after you edit the dependencies by hand, see [Manage Dependencies](#manage-dependencies).

---
## Run Scripts Locally

Create a `run_local.sh` file and place it in the project root. 

```bash
#!/bin/bash

# Create .venv and install the dependencies from uv.lock
uv sync --locked

# Check if GITHUB_TOKEN is set
if [ -z "$GITHUB_TOKEN" ]; then
  echo "Error: GITHUB_TOKEN environment variable is not set."
  exit 1
fi

# Set necessary environment variables
export INPUT_GITHUB_TOKEN="$GITHUB_TOKEN"
export INPUT_VERSION_TAG="v1.2.3"
export INPUT_GITHUB_REPOSITORY="AbsaOSS/version-tag-check"

# Run the main script
uv run python main.py
```

### Make the script executable

To avoid permission errors, make sure to give the script execute permissions:

```bash
chmod +x run_local.sh
```

Now you can run the script anytime with:

```bash
./run_local.sh
```

---
## Lint and Format with Ruff

This project uses [Ruff](https://docs.astral.sh/ruff/) as its linter and formatter.
The configuration is in `pyproject.toml` under `[tool.ruff]`, and the maximum line length is 120 characters.
Ruff checks the whole repository, the `tests/` directory included.

The lint rules cover:

- style, unused code, import order, naming and missing docstrings (`E`, `W`, `F`, `I`, `N`, `D1`)
- likely bugs and outdated syntax (`B`, `UP`)
- Pylint rules (`PL`), keeping the argument, branch, return and statement limits of the former `.pylintrc`
- security issues (`S`, the flake8-bandit rules)
- cyclomatic complexity (`C90`), at most 10 per function

Tests skip the docstring rules and a few rules that do not fit test code, such as `S101` for `assert`.
See `[tool.ruff.lint.per-file-ignores]` in `pyproject.toml`.

### Run Ruff

```shell
make lint           # lint
make format-check   # check the formatting
make format         # apply fixes, sort imports and reformat the files
```

`make format` also applies the lint fixes that Ruff considers safe. `make lint` reports what is left.

To check a specific file, follow the pattern `uv run ruff check <path_to_file>/<name_of_file>.py`.

When a finding is intentional, silence it on its line with `# noqa: <code>`, e.g. `# noqa: PLR0911`,
and make the reason clear from the code or a comment.

### Expected Output

This is an example of the expected console output after running the linter:
```console
All checks passed!
```

---

## Run mypy Tool Locally

This project uses the [mypy](https://mypy.readthedocs.io/en/stable/) 
tool which is a static type checker for Python.

> Type checkers help ensure that you’re using variables and functions in your code correctly.
> With mypy, add type hints (PEP 484) to your Python programs, 
> and mypy will warn you when you use those types incorrectly.

The mypy configuration is in the `pyproject.toml` file.

mypy checks the whole repository, the `tests/` directory included. `pyproject.toml` sets `disallow_untyped_defs`,
so every function, method, test, fixture and helper needs parameter types and a return type (`-> None` for a test).

### Run my[py]

Run my[py] on all files in the project.
```shell
make types
```

To run my[py] check on a specific file, follow the pattern `uv run mypy <path_to_file>/<name_of_file>.py`.

Example:
```shell
uv run mypy version_tag_check/version_tag_check_action.py
``` 

### Expected Output

This is an example of the expected console output after running the tool:
```console
Success: no issues found in 1 source file
```

---

## Run Unit Tests with Pytest

Unit tests are written using the Pytest framework and are located under `tests/unit/`.

To run only unit tests (excluding integration tests), use the following command:
```shell
uv run pytest -v tests/unit/
```

You can modify the directory to control the level of detail or granularity as per your needs.

---

## Run Integration Tests with Pytest

Integration tests are located under `tests/integration/` and are marked with `@pytest.mark.integration`.

These tests run the action entrypoint (`main.py`) in a subprocess and patch `GitHubRepository` in the child process to avoid real network calls.
Inputs are provided via the same environment variables used by the action (`INPUT_GITHUB_TOKEN`, `INPUT_GITHUB_REPOSITORY`, `INPUT_VERSION_TAG`, `INPUT_SHOULD_EXIST`).

Prerequisites:

- Perform the [setup of python venv](#set-up-python-environment).

Run only integration tests:

```shell
make test-integration
```

Run everything except integration tests:

```shell
make test
```

---
## Code Coverage with pytest-cov

This project uses the [pytest-cov](https://pypi.org/project/pytest-cov/) plugin to generate test coverage reports.
The objective of the project is to achieve a minimum score of 80 %. We do exclude the `tests/` file from the coverage report.

`make coverage` runs the unit tests with coverage and fails when it drops under 80 %.

To also generate an HTML report, run the following command:
```shell
make coverage-html
```

See the coverage report on the path:

```shell
open htmlcov/index.html
```

---
## Audit Dependencies with uv

`make audit` runs `uv audit`. It checks every package in `uv.lock`, runtime and dev dependencies alike,
for known vulnerabilities in the [OSV](https://osv.dev/) database and fails when it finds one.
`uv audit` is still a preview feature of uv, so the `Makefile` opts in with `--preview-features audit-command`.

The usual fix is to update the affected package, see [Manage Dependencies](#manage-dependencies).
When no fixed release exists yet, add `--ignore-until-fixed <ID>` to the `audit` target in the `Makefile`,
with a comment that explains why the finding does not affect this project.

---
## Manage Dependencies

- Runtime dependencies are listed in `[project] dependencies` in `pyproject.toml`.
  The action installs only these for its users, so keep the list short.
- Development tools are listed in the `dev` group under `[dependency-groups]`.
- Both lists pin exact versions, and `uv.lock` pins the whole dependency tree with hashes.

```shell
uv add "<package>==<version>"         # add a runtime dependency
uv add --dev "<package>==<version>"   # add a development tool
uv lock                               # update uv.lock after editing pyproject.toml by hand
```

Commit `pyproject.toml` and `uv.lock` together. Dependabot (`.github/dependabot.yml`) proposes weekly updates for both.

The action installs its runtime dependencies with pip from `requirements-action.txt`, which is generated from `uv.lock`.
Run `make requirements` after every change of the runtime dependencies and commit the file too.
A Dependabot pull request that changes them fails `Action Requirements Check` until you do so on its branch.

The uv version for CI is pinned in `.github/actions/setup-dev-python-env/action.yml`. Bump it together with
`astral-sh/setup-uv` there: the pinned setup-uv verifies the uv download only against the checksums it ships with.

---
## Releasing

This project uses GitHub Actions for deployment draft creation. The deployment process is semi-automated by a workflow defined in `.github/workflows/release_draft.yml`.

- **Trigger the workflow**: The `release_draft.yml` workflow is triggered on workflow_dispatch.
- **Create a new draft release**: The workflow creates a new draft release in the repository.
- **Finalize the release draft**: Edit the draft release to add a title, description, and any other necessary details related to the GitHub Action.
- **Publish the release**: Once the draft is ready, publish the release to make it publicly available.

---
## Development Flow with GitHub Copilot

This repository is configured to use GitHub Copilot in three main ways:

- GitHub Codespaces / GitHub web UI – PR‑centric, great for reviews and quick changes.
- Local IDE (VS Code) – day‑to‑day coding, navigation and refactoring.
- Web Copilot at https://github.com/copilot – repo‑aware chat in the browser.

All flows rely on:

- `.github/copilot-instructions.md` – repo‑specific context and coding rules.
- `.github/copilot-review-rules.md` – expectations for default and double‑check reviews.
- Optional agent profiles.

### Common Preparation

Before you start, make sure you:

1. Have read `.github/copilot-instructions.md` and `.github/copilot-review-rules.md`.
2. Use `SPEC.md` and `TASKS.md` for any non‑trivial feature.
3. Know which agent to use for the activity (planning, coding, testing, review).

---

### Flow A – GitHub / Codespaces Chat

Use this flow when you:

- Work directly in a GitHub Codespace.
- Do planning, code review or small fixes from the browser.

**Typical steps**

1. **Open context**

   - Open the relevant PR, issue, or file in GitHub / Codespaces.
   - Start a Copilot chat in the Codespace.

2. **Plan with agents (optional)**

   - For epics or larger changes:
     ```markdown
     @copilot (Architect agent) Based on this issue and SPEC.md, outline a 3–5 step plan.
     ```

3. **Implement small changes**

   ```markdown
   @copilot Using .github/copilot-instructions.md, update this file to satisfy TASKS.md item 2.

---
### Flow B – Local IDE (VS Code) Chat

Use this flow for everyday development on your machine.

**Typical steps**

1. Start from SPEC/TASKS
    ```
    @copilot Here is SPEC.md and TASKS.md. Help me implement tasks one by one, starting from task 1. After each task, propose tests before moving on.
    ```

2. Choose the right agent
    - Planning → Architect / BA / PM agent.
    - Coding help → Junior Dev or Senior Dev agent.
    - Test design → Tester / Test Automation agent.

3. Implement + test in small loops
    - Implement one task.
    - Run tests locally and fix issues.
    - Commit when green.

4. Prepare PR and push
    - Keep PRs small and focused.
    - Link SPEC/TASKS and issues in the PR description.

5. Use Copilot review in GitHub
    - Then follow Flow A’s review steps.

---
### Flow C – Web Copilot (github.com/copilot)

Use this flow when you:
- Are away from your IDE or Codespace.
- Want to explore ideas, refactor plans, or multi‑repo questions.
- Need help understanding existing code or architecture before changing it.

**Typical steps**

1. Open Web Copilot
    - Go to https://github.com/copilot and start a new chat.
    - If needed, point Copilot at this repository (by link or name).
2. Explore or clarify before coding
    - Examples:
      ```markdown
      I’m working on <feature> in <repo>. Here is SPEC.md and TASKS.md.
      Summarise the current design and suggest any risky areas to watch.
      ```
      ```markdown
      Show me how version-tag-check validates tags today and where tests live.
      Propose a safe way to extend it for pre-release tags.
      ```
3. Design and planning with agents
    - Use role agents (Architect, BA, PM, Tester) from the web UI if available in your plan.
    - Keep the conversation focused on:
      - Clarifying requirements and edge cases.
      - Proposing plans and test strategies.
      - Generating drafts for SPEC/TASKS or docs.
4. Hand off to IDE or Codespace
    - Once you have a plan or code snippets:
      - Copy relevant parts into local files or a branch in a Codespace.
      - Continue implementation using Flow A or Flow B.

Web Copilot is best for thinking and exploration; final implementation, tests, and reviews should still happen in the IDE/Codespace flows.
