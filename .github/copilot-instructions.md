Copilot instructions for version-tag-check

Purpose
This repo contains a Python 3.11 GitHub Action that validates semantic version tags like v1.2.3 against tags in a GitHub repository.

Context
- Composite action defined in action.yml
- Entry script is main.py
- Core code in version_tag_check (Version, NewVersionValidator, VersionTagCheckAction)
- Inputs are read from env vars: INPUT_GITHUB_TOKEN, INPUT_VERSION_TAG, INPUT_GITHUB_REPOSITORY, INPUT_SHOULD_EXIST

Coding guidelines
- Keep changes small and focused
- Prefer clear, explicit code over clever tricks
- Do not change existing error messages or log texts without a good reason, because tests check them
- Keep behaviour of action inputs stable unless the contract is intentionally updated

Python and style
- Target Python 3.11 or later
- Follow the current patterns in version_tag_check
- Type every function and method: parameter types and a return type; mypy fails on a missing hint
- Use logging, not print, and keep logging wired through version_tag_check.utils.logging_config

Testing
- Use pytest with tests located in tests/
- Test behaviour: return values, raised errors, log messages, exit codes
- When touching version parsing or increment rules, extend tests in:
	tests/unit/test_version.py
	tests/unit/test_version_validator.py
	tests/unit/test_version_tag_check_action.py
- Type every test function, fixture and helper: parameter types and a return type (`-> None` for a test); mypy checks tests/ and fails on a missing hint
- Mock GitHubRepository and environment variables; do not call the real GitHub API in unit tests

Tooling
- uv manages the environment and dependencies; the Makefile runs every quality gate, and CI runs the same targets
- Run `make qa` before handing over a change; it must pass, there is no score threshold
- Lint and format with Ruff using pyproject.toml, tests/ included; lint rules include security (S) and complexity (C90)
- Fix Ruff findings rather than silencing them; when a `# noqa: <code>` is justified, keep it on the one line
- Run mypy over the whole repository, tests/ included, and prefer fixing types instead of ignoring errors
- Use pytest-cov and keep coverage at or above 80 percent
- `uv audit` must pass for runtime and dev dependencies

Dependencies
- Runtime dependencies go in `[project] dependencies` in pyproject.toml; the action installs only these for its users
- Development tools go in the `dev` group under `[dependency-groups]`
- Pin exact versions, then run `uv lock` and `make requirements`; commit pyproject.toml, uv.lock and requirements-action.txt together
- uv.lock is the single source of pinned versions; requirements-action.txt is generated from it, never edit it by hand

Architecture notes
- Action must work on a GitHub Actions runner with only the runtime dependencies from uv.lock
- action.yml installs requirements-action.txt with pip into a venv in the action directory; keep it free of third-party actions and PATH changes
- Keep Version and NewVersionValidator free of I/O and environment access
- Route new behaviour that affects action inputs or outputs through VersionTagCheckAction

Pull Request
- When opening a Pull Request, always include a section formatted as follows:

Release Notes:
- Change number 1
- Change number 2

Guidelines:
- Begin the section with the heading `Release Notes:` (including the colon).
- List each user-facing change as a separate bullet point.
- Use clear, concise language for each change.

File overview
- main.py: sets up logging and runs the action
- action.yml: composite action definition
- version_tag_check/version.py: Version model and comparison
- version_tag_check/version_validator.py: new version increment rules
- version_tag_check/version_tag_check_action.py: orchestration and input validation
- version_tag_check/github_repository.py: GitHub API wrapper
- version_tag_check/utils/: helpers including gh_action and logging_config

Review rules
- See `.github/copilot-review-rules.md` for default and double-check review expectations.

Common commands
- Create .venv and install deps from uv.lock:
  - make install
- Run every quality gate (as CI does):
  - make qa
- Single gates:
  - make lint
  - make format-check (make format to apply)
  - make types
  - make coverage (unit tests with coverage, 80 percent minimum; make test runs them without coverage)
  - make test-integration
  - make audit
  - make requirements-check (make requirements to regenerate)
- Run a tool directly:
  - uv run pytest tests/unit/test_version.py
  - uv run ruff check --fix .

Learned rules
- Keep error messages stable; tests assert on exact strings
- Do not change exit codes for existing failure scenarios
