# BadgeProof GitHub Action smoke-test fixture

`smoke-proposal.json` deliberately uses the OpenSSF proposal status
`?` ("unknown / not proposed"). This keeps the fixture from making
any compliance claim while allowing CI to verify that the composite
Action can load the package, execute the CLI, and emit a JSON report.
