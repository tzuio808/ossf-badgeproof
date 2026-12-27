# Contributing

Thanks for considering a contribution.

## Development

- Python 3.11 or newer.
- Runtime dependencies are intentionally empty.
- Install test tools with: python -m pip install -e '.[test]'
- Run tests with: pytest -q
- Run lint with: ruff check .

## Pull requests

- Explain the problem and the expected behavior.
- Add or update tests for behavior changes.
- Keep catalog changes tied to a pinned upstream revision and update NOTICE.md.
- Do not claim that a syntactically valid proposal proves real-world compliance.
- Avoid introducing network calls into the validation path.

By submitting a contribution, you confirm that you are authorized to submit it under the repository's MIT source-code license and applicable notices for data.
