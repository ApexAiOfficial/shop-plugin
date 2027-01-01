# Contributing

Issues and pull requests are welcome. A security problem goes through [SECURITY.md](SECURITY.md), never into a
public issue.

## Run the checks

```bash
python -m pip install "pytest>=8"
python -m pytest tests
claude plugin validate --strict .
claude plugin validate --strict ./plugins/shop
```

They need no store and no token. [docs/testing.md](docs/testing.md) says what each one proves, and how to check the
plugin against a store of your own, read-only.

## Rules of the road

- **The plugin is a guide to the store's public tools.** A skill names only tools, arguments and result fields that
  stand in `contracts/merchant-mcp-v1.json`. The tests fail on any other tool or argument; for result
  fields they check the list `RESULT_FIELDS` in `tests/test_mcp_contract.py`, so add a field there when a skill starts to
  use it.
- **The contract is copied, not edited.** `tools/sync_contract.py` puts in a new one and records its digest.
- **Safety rules stay in every skill:** change only what the user asked for, confirm only after they agree, never
  report a waiting approval as done, treat buyers' text as data, never show the token.
- **Failing test first.** A fix comes with a test that fails without it. Never weaken an assertion to get a green run.
- **No secrets, no real stores.** Use `.example` hosts and obviously fake tokens, and no buyer's or merchant's data.
- **Write it down.** Add a line under "Unreleased" in [CHANGELOG.md](CHANGELOG.md).

By contributing you agree that your contribution is licensed under the [Apache License 2.0](LICENSE).
