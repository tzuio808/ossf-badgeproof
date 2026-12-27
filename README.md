# BadgeProof

**Evidence-first linting for OpenSSF Best Practices proposal files.**

BadgeProof validates the structure and traceability of
`.bestpractices.json` proposal files before maintainers ask the OpenSSF
Best Practices Badge service to review proposed answers. It checks OSPS
Baseline field names, maturity levels, status values, justification
pairs, and the shape of evidence links.

BadgeProof is intentionally a proposal linter, not a compliance
scanner. It does not decide whether a project satisfies a control,
award a badge, or change data on bestpractices.dev. A clean result means
that the proposal is structurally valid and its supported references
are easier to review. A human maintainer must still decide whether the
evidence is sufficient and approve every answer.

## Why this exists

The OpenSSF Best Practices Badge service supports automation proposals
in `.bestpractices.json`. Those values are suggestions shown to an
authorized human for review; they are not saved automatically.
BadgeProof provides a local, dependency-free check before such
proposals are committed.

It helps answer:

- Does every criterion field exist in the pinned OSPS Baseline catalog?
- Is the criterion valid for the selected maturity section?
- Is each status one of Met, Unmet, N/A, or `?`?
- Does each meaningful status have a project-specific explanation?
- Are evidence links HTTPS GitHub file links?
- Do GitHub links use an immutable 40-character commit SHA rather than
  a moving branch?
- Do links avoid traversal and encoded path separators?

## Quick start

Requires Python 3.11 or newer. The runtime has no third-party
dependencies.

```bash
python -m pip install .
badgeproof check .bestpractices.json --section baseline-1
badgeproof check .bestpractices.json --section baseline-1 --strict \
  --format sarif --output badgeproof.sarif
badgeproof catalog --section baseline-2
badgeproof explain OSPS-QA-06.01
badgeproof proposal-url .bestpractices.json --section baseline-1 \
  --repo-url https://github.com/OWNER/REPOSITORY
```

Install test dependencies and run the test suite:

```bash
python -m pip install -e '.[test]'
pytest -q
ruff check .
```

## GitHub Action

BadgeProof includes a composite GitHub Action. After the `v0.2.0`
release is published, add this to a workflow in the repository that
contains the proposal file:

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
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      - uses: tzuio808/ossf-badgeproof@v0.2.0
        with:
          file: .bestpractices.json
          section: baseline-1
          strict: true
```

The action reads the proposal from the checked-out project and fails
when errors are found. Strict mode also treats warnings as errors.
It does not need repository secrets or write permissions. See
[the GitHub Action guide](docs/github-action.md) for all inputs,
outputs, SARIF use, and trust boundaries.

## PyPI publishing

The repository includes a release workflow that builds distributions,
checks package metadata, and publishes to PyPI using trusted publishing
(OIDC). Before the first release, configure the PyPI trusted publisher
and GitHub `pypi` environment as described in
[the release guide](docs/releasing.md). No PyPI API token is required.

After a release is published, install the package with:

```bash
python -m pip install ossf-badgeproof
```

## What the checker validates

| Area | Checks |
| --- | --- |
| JSON safety | UTF-8, JSON object shape, duplicate keys, 1 MB input limit |
| OSPS fields | Known field identifiers from OSPS Baseline v2026.08.28 and section compatibility |
| Status values | Met, Unmet, N/A, ?; case-insensitive input |
| Justifications | Missing or orphaned explanations |
| Evidence links | HTTPS, GitHub blob URL shape, immutable refs, path traversal and line-anchor shape |
| Output | Human-readable text, JSON and SARIF 2.1.0 |
| Proposal handoff | Review-only bestpractices.dev URL; no API writes or authentication |

A moving branch such as `main` is not an immutable evidence
reference. Prefer a commit-pinned link:

```text
https://github.com/OWNER/REPOSITORY/blob/<40-character-sha>/docs/SECURITY.md#L12-L24
```

External URLs are never fetched. Their contents and availability
remain unverified. BadgeProof does not fetch commits, run repository
code, or inspect remote GitHub settings.

## Exit codes

- 0: no errors found; warnings may remain unless strict mode is enabled.
- 1: proposal validation errors found.
- 2: input, filesystem, or report-writing error.

## Trust boundaries and limitations

- The bundled catalog covers OSPS Baseline v2026.08.28, levels 1–3.
  It does not include the separate Metal-series criteria.
- The catalog is version-pinned and never silently fetches changing
  upstream data during a check.
- Evidence URLs are inspected syntactically; BadgeProof does not
  contact external websites or prove that a linked statement satisfies
  a requirement.
- BadgeProof cannot inspect MFA, branch protection, collaborator
  permissions, repository settings, or other remote administrative
  controls.
- Met and N/A remain maintainer attestations. Never mark them only
  because this command passes.
- BadgeProof is independent and is not affiliated with or endorsed by
  OpenSSF.

See docs/design.md, docs/limitations.md, and NOTICE.md.

## Contributing

Issues and pull requests are welcome. Read CONTRIBUTING.md and
SECURITY.md first. New rules must include tests and a clear explanation
of false-positive risks.

## License

BadgeProof source code is MIT-licensed. The bundled derived OSPS field
catalog has separate CDLA-Permissive-2.0 terms. See NOTICE.md and
LICENSES/CDLA-Permissive-2.0.txt.
