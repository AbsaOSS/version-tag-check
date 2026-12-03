# Action reference

## Purpose

This page is the action's full reference: what the runner needs, what the action checks, every input, the output
and the errors.

Read before: [README](../README.md) · Next: [Qualifier specification](qualifier-spec.md)

## Contents

- [Prerequisites](#prerequisites)
- [Checks](#checks)
- [Inputs](#inputs)
- [Outputs](#outputs)
- [Errors](#errors)

## Prerequisites

- Python 3.11 or later is on `PATH` as `python`; the caller prepares it with `actions/setup-python`
  - Below 3.11 the step fails before it installs anything.
- The step's environment has `GITHUB_TOKEN`: a token that can read the repository's tags
  - `secrets.GITHUB_TOKEN` is enough for the calling repository.
- `pip` of that Python reaches PyPI once per run, to fetch a hash-pinned uv
- The action installs its own dependencies from `uv.lock` into a venv inside the action directory
  - It never changes the caller's workspace, interpreter or `PATH`.
  - How it builds the venv: [Action venv](../DEVELOPER.md#action-venv).
- It runs on Linux runners: its steps use bash and GNU `grep -P`

## Checks

The action runs three checks in order, and stops at the first failure:

1. **Format**: the tag is `vX.Y.Z`, `vX.Y.Z-QUALIFIER` or `vX.Y.ZrcN` ([qualifier specification](qualifier-spec.md#2-supported-version-format)).
2. **Presence**: the tag is in the repository, compared as a release: `v1.2.3rc1` and `v1.2.3-RC1` are one.
3. **Increment**: the tag is a valid next version of the latest tag ([precedence rules](qualifier-spec.md#4-version-precedence-rules)).

| Tag in the repository | `should-exist` | Increment check | Result |
|---|---|---|---|
| yes | `true` | skipped | passes: the tag exists as expected |
| no | `true` | skipped | fails: the tag does not exist |
| yes | `false` | skipped | fails: the tag exists already |
| no | `false` | valid | passes: a new, valid next tag |
| no | `false` | invalid | fails: a new tag that skips or repeats a version |

- A repository with no version tag accepts any well-formed tag as its first.
- Repository tags that are not versions, such as `latest`, are ignored.
- `vX.Y.ZrcN` is accepted from the release after `v1.0.0`; with `v1.0.0`, write `vX.Y.Z-RCn`.

## Inputs

| Input | Required | Default | Meaning |
|---|---|---|---|
| `github-repository` | yes | | the repository whose tags the new tag is checked against, as `owner/repo` |
| `version-tag` | yes | | the tag to check, such as `v1.2.3`, `v1.2.3-RC1` or `v1.2.3rc1` |
| `should-exist` | no | `false` | `true` checks only that the tag exists and skips the increment check |

## Outputs

The action sets no output. A failed check fails the step, with the reason in the log and as the step's error.

## Errors

| Message | Cause |
|---|---|
| `Failure: GITHUB_TOKEN is not set correctly.` | the step's environment has no `GITHUB_TOKEN` |
| `Failure: GITHUB_REPOSITORY is not set correctly.` | `github-repository` is empty |
| `Failure: GITHUB_REPOSITORY is not in the correct format.` | `github-repository` is not `owner/repo` |
| `Failure: VERSION_TAG is not set correctly.` | `version-tag` is empty |
| `Invalid version tag '<tag>'. Expected vX.Y.Z, …` | the tag matches no supported format |
| `Invalid qualifier '<qualifier>'. Allowed qualifiers are: …` | the qualifier is none of the allowed ones |
| `The tag already exists in the repository.` | `should-exist` is `false` and the tag, in any spelling, exists |
| `The tag does not exist in the repository.` | `should-exist` is `true` and the tag does not exist |
| `New tag is not valid increment.` | the tag is not one step above the latest tag; the log line before it names the latest tag |

- When the tag exists in its other spelling, the log names the spelling it found.
- A failure to read the tags from the GitHub API fails the step with the API's status code.
