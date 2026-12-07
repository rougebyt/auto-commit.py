# Contributing

Bug reports, documentation improvements, and focused code changes are welcome.

## Development setup

Use Python 3.9 or newer and Poetry:

```bash
poetry install
```

Before opening a pull request, run the project checks:

```bash
poetry run pytest
poetry run ruff check .
poetry run black --check .
```

## Pull requests

- For larger changes, open an issue first to agree on the approach.
- Keep changes focused and add tests for behavior changes. Git integration tests should use temporary repositories.
- Update the README or other documentation when user-facing behavior changes.
- Do not include credentials, generated files, or unrelated formatting changes.
- Describe the behavior changed and the checks you ran in the pull request.

The CLI commits only staged changes. When testing it manually, use a disposable Git repository and stage only the files intended for the test.