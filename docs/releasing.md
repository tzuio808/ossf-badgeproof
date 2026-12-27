# Releasing BadgeProof

This document describes the maintainer steps for publishing a BadgeProof
release and making the matching GitHub Action revision available.

## Before the first PyPI release

1. Confirm that the distribution name `ossf-badgeproof` is available
   on PyPI and that the project owner controls the corresponding PyPI
   project.
2. In PyPI project settings, configure a trusted publisher for:
   - Owner: `tzuio808`
   - Repository: `ossf-badgeproof`
   - Workflow filename: `publish.yml`
   - Environment: `pypi`
3. Create the `pypi` GitHub Actions environment in this repository.
   Add a required reviewer if release approval is desired.
4. Confirm that `pyproject.toml`, `src/badgeproof/__init__.py`,
   and `CHANGELOG.md` contain the same release version.
5. Review the build and publishing workflow before creating a release.

The workflow separates distribution building from publishing. The
build job verifies that the GitHub release tag matches the package
version, builds the source distribution and wheel, runs `twine check`,
and stores the checked distributions as a short-lived artifact. A
separate protected job downloads that artifact and publishes it using
PyPI trusted publishing (OIDC). Do not add a PyPI API token to
repository secrets.

## Publish a release

1. Merge the release-ready changes to `main`.
2. Create and push a version tag matching the package version, e.g.
   `v0.2.0`.
3. Create a GitHub Release from that tag and publish it.
4. The `Publish to PyPI` workflow builds and validates the package,
   then publishes the same build artifacts using the configured trusted
   publisher.
5. Verify the files and metadata on PyPI, then install the released
   package in a clean environment and run `badgeproof --version`.

## GitHub Action version

The GitHub Action is self-contained and installs the Python project
from the exact action revision checked out by GitHub Actions. Once
`v0.2.0` has been released, consumers can pin their workflow to
`tzuio808/ossf-badgeproof@v0.2.0`.

Treat published version tags as immutable. For a future fix, create a
new patch release and tag rather than moving an existing release tag.

## Release checklist

- [ ] Version is consistent in package metadata, Python module, and changelog.
- [ ] CI passes on the release commit.
- [ ] PyPI trusted publisher and GitHub environment are configured.
- [ ] Build and metadata checks pass.
- [ ] GitHub Release is published only after reviewing the diff.
- [ ] PyPI install and the documented GitHub Action example are verified.
