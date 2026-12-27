# Design and trust boundaries

BadgeProof is a local proposal linter.

## Data flow

1. Read one bounded UTF-8 JSON object.
2. Reject duplicate JSON keys.
3. Validate criterion identifiers against the version-pinned catalog.
4. Validate status values and explanation pairing.
5. Inspect evidence URL syntax without fetching remote resources.
6. Render text, JSON, or SARIF output.

## Trust boundaries

- Proposal files are untrusted input.
- The local filesystem is read only.
- Evidence URLs are treated as references, never as proof of compliance.
- No remote authentication or badge-service writes occur.
- A maintainer remains responsible for every status and justification.

The catalog is pinned to a known upstream revision. Updating it is a deliberate maintenance operation that must update the version and attribution notice.
