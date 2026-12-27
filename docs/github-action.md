# GitHub Action

BadgeProof provides a composite GitHub Action for validating an
OpenSSF Best Practices `.bestpractices.json` proposal during pull
requests and pushes.

The action installs BadgeProof from the exact action revision selected
by the workflow. It does not need a PyPI account, API token, or secret.
The consuming workflow must check out the repository being validated
before invoking the action.

## Usage

After the `v0.2.0` release has been published, add a workflow such as:

```yaml
name: OpenSSF proposal validation

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  badgeproof:
    runs-on: ubuntu-latest
    steps:
      - name: Check out source
        uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1

      - name: Validate OpenSSF proposal
        uses: tzuio808/ossf-badgeproof@v0.2.0
        with:
          file: .bestpractices.json
          section: baseline-1
          strict: true
```

The example intentionally uses read-only repository permissions.
BadgeProof only reads the proposal file and writes an optional local
report; it does not modify the repository or submit answers to
bestpractices.dev.

## Inputs

| Input | Default | Description |
| --- | --- | --- |
| `file` | `.bestpractices.json` | Proposal file path |
| `section` | `baseline-1` | `baseline-1`, `baseline-2`, or `baseline-3` |
| `strict` | `false` | Treat warnings as errors |
| `repo-url` | empty | Canonical repository URL used when comparing GitHub evidence links |
| `format` | `text` | `text`, `json`, or `sarif` |
| `output` | empty | Optional report path; its parent directory must already exist |
| `python-version` | `3.12` | Python runtime |

The action fails with BadgeProof's non-zero exit code when validation
finds errors. With `strict: true`, warnings are also treated as errors.

## SARIF output

To write a SARIF report for later upload by a separate code-scanning
step, configure:

```yaml
      - name: Validate proposal
        id: badgeproof
        uses: tzuio808/ossf-badgeproof@v0.2.0
        with:
          section: baseline-1
          format: sarif
          output: badgeproof.sarif
```

Uploading SARIF is deliberately not built into this action. Projects
that choose to upload it should add a separate upload step and grant
only the permissions that step requires.

## Trust boundaries

- The action validates proposal structure and evidence-link syntax.
- It does not determine whether a criterion is actually satisfied.
- It does not fetch external links, inspect GitHub settings, or prove
  that an evidence page supports a claim.
- It never submits or saves answers on behalf of a maintainer.
- Keep `strict` and section selection aligned with the project's own
  review policy; a clean result is not a security certification.
