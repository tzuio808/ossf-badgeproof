# BadgeProof

**Evidence-first linting for OpenSSF Best Practices proposal files.**

BadgeProof checks the structure and traceability of `.bestpractices.json` files before maintainers ask the OpenSSF Best Practices Badge service to review proposed answers. It validates OSPS Baseline field names and status values, checks justification pairs, and inspects GitHub evidence links for mutable refs, missing files, unsafe paths, and incorrect line anchors.

BadgeProof is intentionally a *proposal linter*, not a compliance scanner. It does not decide whether a project satisfies a control, award a badge, or change data on `bestpractices.dev`. A clean result means the proposal is structurally valid and its supported local references are reviewable. A human maintainer must still decide whether the evidence is sufficient and approve every answer.

## Quick start

Requires Python 3.11 or newer. The runtime has no third-party dependencies.

```bash
python -m pip install .
badgeproof check .bestpractices.json --section baseline-1 --strict --require-lines
badgeproof explain OSPS-QA-06.01
badgeproof catalog --section baseline-1
```

The full documentation, source code, tests, and CI workflow are being added in the next project commit.
