# Version Tag Check

[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](https://opensource.org/licenses/Apache-2.0)

## Purpose

A GitHub Action that fails a workflow when a new version tag is malformed or is not a valid next version of the
repository's existing tags. It runs before a release tags a commit, so a wrong tag is never cut.

## Contents

- [Overview](#overview)
- [Usage](#usage)
- [Inputs and outputs](#inputs-and-outputs)
- [Where next](#where-next)
- [Developer Guide](#developer-guide)
- [Contributing](#contributing)
- [License](#license)
- [Contact](#contact)

## Overview

- Checks the tag's format: `v1.2.3`, or `v1.2.3-RC1` with a qualifier → [Supported version format](docs/qualifier-spec.md#2-supported-version-format)
- Knows six qualifiers: `-SNAPSHOT`, `-ALPHA`, `-BETA`, `-RC1` to `-RC99`, `-RELEASE` and `-HF1` to `-HF99` → [Allowed qualifiers](docs/qualifier-spec.md#3-allowed-qualifiers-and-patterns)
- Accepts the PEP 440 spelling `v1.2.3rc1` as the same release as `v1.2.3-RC1`, from the release after `v1.0.0` → [PEP 440 release candidate](docs/qualifier-spec.md#23-pep-440-release-candidate)
- Checks that the tag is one step above the latest tag: a patch, minor or major bump, or a later qualifier → [Version precedence rules](docs/qualifier-spec.md#4-version-precedence-rules)
- With `should-exist: true`, checks only that the tag exists, for a step that reads a released tag → [Checks](docs/action.md#checks)
- Runs in the `Draft Release` workflows of the AbsaOSS actions, before the tag is pushed

## Usage

One step before a release tags a commit, with `actions/setup-python` before it
([Prerequisites](docs/action.md#prerequisites)):

```yaml
- uses: actions/setup-python@v7
  with:
    python-version: '3.14'

- name: Check the new version tag
  uses: AbsaOSS/version-tag-check@v1.0.0
  env:
    GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
  with:
    github-repository: ${{ github.repository }}
    version-tag: ${{ github.event.inputs.tag-name }}
```

What fails the step, and what each failure means: [Errors](docs/action.md#errors).

## Inputs and outputs

Every input at a glance; required flags, defaults and formats are in the [action reference](docs/action.md#inputs).

- `github-repository` (required): the repository whose tags the new tag is checked against, as `owner/repo`
- `version-tag` (required): the tag to check, such as `v1.2.3` or `v1.2.3-RC1`
- `should-exist`: `true` checks only that the tag exists; `false`, the default, checks a new tag

The action sets no output: it passes or fails the step ([Outputs](docs/action.md#outputs)).

## Where next

| I want to… | Read |
|---|---|
| set every input, know what is checked and read an error | [Action reference](docs/action.md) |
| know every allowed qualifier and how tags are ordered | [Qualifier specification](docs/qualifier-spec.md) |
| draft release notes from the tag this action checked | [generate-release-notes](https://github.com/AbsaOSS/generate-release-notes) |
| set up the repository, run the gates, cut a release | [Developer guide](DEVELOPER.md) |
| contribute a change | [Contributing](CONTRIBUTING.md) |

## Developer Guide

Setup, the gates, a local run, the action's venv, CI, versioning, the release, the Copilot flow and the page rules:
[DEVELOPER.md](DEVELOPER.md).

## Contributing

Contributions are welcome. Bug reports, feature requests, and branch and pull request rules:
[CONTRIBUTING.md](CONTRIBUTING.md).

## License

Licensed under the Apache License 2.0; see [LICENSE](LICENSE).

## Contact

Maintained by [ABSA Group Limited](https://github.com/AbsaOSS). Open a
[GitHub Issue](https://github.com/AbsaOSS/version-tag-check/issues) for a bug or a feature request, or ask in
[GitHub Discussions](https://github.com/AbsaOSS/version-tag-check/discussions).
