# Version Tag Check: developer guide

## Purpose

This page is how to change this repository: setup, the quality gates, a local run, how the action installs its
dependencies, what CI runs, how a release is versioned and cut, the Copilot flow, and the page rules.

Read before: [README](README.md) · Next: [Contributing](CONTRIBUTING.md)

## Contents

- [Setup](#setup)
- [Gates](#gates)
- [Run locally](#run-locally)
- [Action venv](#action-venv)
- [CI](#ci)
- [Versioning](#versioning)
- [Release](#release)
- [Copilot flow](#copilot-flow)
- [Writing documentation](#writing-documentation)

## Setup

1. Install [uv](https://docs.astral.sh/uv/getting-started/installation/) 0.12 or later and GNU Make; on Windows, use
   Git Bash or WSL.
2. Run `make setup`: `uv sync --locked` creates `.venv` with the runtime and development dependencies of `uv.lock`.
3. Run a tool in it with `uv run`, for example `uv run pytest tests/unit/test_version.py`.

- The supported floor is Python 3.11, as `pyproject.toml` `requires-python` states.
- Runtime dependencies are in `[project].dependencies`, development tools in `[dependency-groups].dev`; both pin
  exact versions.
  - Why: the action installs the runtime list for every caller, so keep it short.
- `uv add "<package>==<version>"` adds a runtime dependency, `uv add --dev …` a tool; after a hand edit, run
  `uv lock`. Commit `pyproject.toml` with `uv.lock`.
- Dependabot proposes weekly updates for both files.

## Gates

`make qa` runs every gate. Run it before opening a pull request; CI runs the same targets, one per job.

| Target | Runs | Gate |
|---|---|---|
| `make lint` | Ruff, with the security (`S`) and complexity (`C90`) rules | clean |
| `make format-check` | Ruff format in check mode; `make format` rewrites the files | clean |
| `make mypy` | mypy over the whole repository, tests included | clean |
| `make test-unit` | pytest over `tests/` but the integration tests, the page checks in `tests/docs/` included | at least 80 % coverage |
| `make test-integration` | the integration tests: `main.py` in a subprocess, with the GitHub API patched | pass |
| `make audit` | `uv audit` of `uv.lock` against the OSV database | no known vulnerability |

- Every target passes `--locked`, so it fails when `uv.lock` does not match `pyproject.toml`.
- `make help` lists every target; `make -k qa` reports every failing gate in one run.
- `uv audit` is a preview feature of uv; the `audit` target opts in with `--preview-features audit-command`.
  - No fixed release yet: add `--ignore-until-fixed <ID>` to the target, with a comment on why it does not apply.

## Run locally

Run the action's script against a real repository, with a token that can read its tags:

```shell
export INPUT_GITHUB_TOKEN="$GITHUB_TOKEN"
export INPUT_GITHUB_REPOSITORY="AbsaOSS/version-tag-check"
export INPUT_VERSION_TAG="v1.2.3"
export INPUT_SHOULD_EXIST="false"
uv run python main.py
```

- Each input reaches `main.py` as `INPUT_<NAME>`, upper case with `_` for `-`, as `action.yml` maps it.
- `run_me_tag.sh` in the repository root is ignored by git: keep a script like the one above there.

## Action venv

`action.yml` installs the runtime dependencies into a venv of its own, from the caller's Python. What the caller
provides: [Prerequisites](docs/action.md#prerequisites).

- A first step checks that `python` on `PATH` is 3.11 or later, and fails otherwise.
- `pip` installs the uv pinned in `uv-bootstrap.txt`, with `--require-hashes`, into a new directory under
  `$RUNNER_TEMP`.
  - Why: no third-party action runs in the caller's job, and the caller's `PATH` stays untouched.
- That uv runs `uv sync --frozen --no-dev`: only the runtime dependencies of `uv.lock`, into `.venv` inside the
  action directory, with the checked interpreter.
- The run step activates that venv and runs `main.py`; every input reaches it through the step's `env:`.
- The uv version is pinned twice, and both pins move together:
  - `uv-bootstrap.txt` for the action; its header shows how to regenerate the hashes.
  - `UV_VERSION` in `.github/workflows/test.yml` for CI, bumped with `astral-sh/setup-uv`.

## CI

| Workflow | Runs on | Does |
|---|---|---|
| `test.yml` | every pull request | one job per gate: `Ruff Lint`, `Ruff Format Check`, `Mypy Type Check`, `Unit Tests`, `Integration Tests`, `Dependency Audit`; then `QA Gate` over them all |
| `check-pr-requirements.yml` | every pull request but Dependabot's | `PR Requirements`: the rules of [CONTRIBUTING.md](CONTRIBUTING.md) |
| `check_pr_release_notes.yml` | pull requests to `master` | `check-release-notes`: release notes present and no `TBD` placeholder |
| `link-check.yml` | pushes to `master`, pull requests | lychee over the changed Markdown files: links and anchors |
| `release_draft.yml` | manual, from `master` | the tag, the release notes and a draft release ([Release](#release)) |
| `dependabot.yml` | Dependabot's pull requests | approval and auto-merge |
| `aquasec-night-scan.yml` | nightly, manual | an Aqua security scan through the organization's reusable workflow and secrets |

- `QA Gate` needs every other `test.yml` job and fails when one fails or is cancelled; a skipped job passes.
  - Why: it always reports, so the ruleset names one test check, and a new job joins it through `needs`.
- The `master` ruleset requires `QA Gate`, `PR Requirements` and `check-release-notes`.
  - Dependabot's skip of `PR Requirements` reports success, so its pull requests still merge.
- The `test.yml` jobs run on Python 3.13 (`PYTHON_VERSION`).
- Every `uses:` is pinned to a full commit SHA, with the version in a trailing comment.
- The PR rules live in `CONTRIBUTING.md`, `.github/pull_request_template.md` and the two PR workflows: change them
  together.

## Versioning

- Releases follow Semantic Versioning: `vMAJOR.MINOR.PATCH`; the latest is `v1.0.0`.
- Callers pin a release tag, such as `@v1.0.0`, or its commit SHA.
- A minor release adds; a patch fixes; a breaking change is a major release, and the release notes give its
  migration.
- The inputs, their defaults and the accepted tag formats are the contract: narrowing one is a breaking change.
- `version` in `pyproject.toml` stays `0.0.0`: the tag is the version, and nothing reads that field.

## Release

1. Merge every change of the release into `master` through a pull request, after `make qa`.
2. Actions → **Draft Release** → **Run workflow** on `master`, with `tag-name` `vX.Y.Z` and `from-tag-name` the
   previous tag → `.github/workflows/release_draft.yml`
   - From the CLI: `gh workflow run release_draft.yml --ref master -f tag-name=vX.Y.Z -f from-tag-name=vX.Y.W`.
3. The workflow checks that the tag is well formed and a valid increment, tags the head of `master` and pushes the
   tag, collects the release notes, then creates a draft release.
4. Review and edit the draft, then click **Publish release**.

- The workflow fails unless it runs from `master` → `.github/workflows/release_draft.yml::Run only from master`
  - Why: callers pin the tag, so it must name a reviewed commit.
- The tag is pushed when the workflow runs, not when the draft is published.
  - Why: deleting a draft leaves its tag; a wrong release is followed by the next patch, never by a moved tag.
- Each merged pull request gives the bullets under its `## Release Notes` heading, one line each: a bullet wrapped
  over two lines is cut after the first.
- An issue or pull request labelled `no RN`, `duplicate`, `invalid` or `wontfix` gives nothing.
- The chapters follow the labels the issue forms set; `operative`, `spike` and `pointer` work is hidden.

## Copilot flow

GitHub Copilot helps in three places; each reads the same repository context.

- `.github/copilot-instructions.md`: the repository's context and coding rules.
- `.github/copilot-review-rules.md`: what a default review and a double-check review look for.
- `.github/agents/`: optional role agents (architect, developer, tester and others).

| Where | Use it for |
|---|---|
| GitHub or a Codespace, in a pull request or issue | planning with an agent, reviews, small fixes |
| VS Code chat | day-to-day coding: one task at a time, with its tests, then a small pull request |
| [github.com/copilot](https://github.com/copilot) | exploring the design or a plan before coding; implement in the IDE |

- Plan a larger change from its issue: ask an agent for three to five steps, then implement them one by one.
- A Copilot review comes before the owner's ([CONTRIBUTING.md § Review](CONTRIBUTING.md#review)).

## Writing documentation

These rules hold for every page: `README.md`, `CONTRIBUTING.md`, `DEVELOPER.md` and every page under `docs/`. This
section is their only copy; they follow the
[living-doc page rules](https://github.com/AbsaOSS/living-doc/blob/master/CONTRIBUTING.md#writing-documentation).

### Pages

| Page | Holds |
|---|---|
| `README.md` | the entry: what the action does, an overview, one usage step, the inputs and outputs at a glance, where next |
| `docs/action.md` | the action reference: prerequisites, every input and output, the errors; the only page that defines an input or output |
| `docs/<topic>.md` | one topic in depth, such as a specification or a feature guide |
| `CONTRIBUTING.md` | issues, branches and pull requests |
| `DEVELOPER.md` | setup, gates, local run, CI, versioning, release and these rules |

- One fact, one page: a fact is defined on one page; other pages name it and link.
- A moved page keeps a redirect stub at its old path: its `# Title`, a blank line and one
  ``Moved to [`<path>`](<link>).`` line. No page links a stub.

### Every page

1. `# Title`.
2. `## Purpose`: one to three sentences on what the page is for; then `Read before:` and `Next:` links where the page
   sits on a reading path. `README.md`'s Purpose says what the action does instead.
3. `## Contents`: one `- [title](#chapter)` line for each other `##` chapter, and nothing else.
4. Only the parts the page needs.

### Parts

| Part | Form |
|---|---|
| Fact or decision list | one line per item |
| Option list | every option with a one-line meaning; complete |
| Why | one indented `Why:` line under a rule, at most 20 words |
| Example | at most 20 lines |
| Prose | only in Purpose and one-line list lead-ins; a block is at most four lines |
| Language | sentences of at most 20 words; active voice; one term per idea |

- Nothing planned is described as available.
- The limits are targets: exceed one only with a reason, in an `<!-- over limit: <reason> -->` comment next to it.

### Checks

| Check | Where |
|---|---|
| Purpose, then Contents listing every other chapter; relative links and anchors resolve; `README.md` reaches every page; no page links a stub; `docs/action.md` and `README.md` list exactly the inputs and outputs of `action.yml` | `tests/docs/test_page_structure.py`, in `make test-unit` |
| external links and their anchors resolve | `.github/workflows/link-check.yml` |

To add a page: put it under `docs/`, give it Purpose and Contents, and link it from `README.md` § Where next.
