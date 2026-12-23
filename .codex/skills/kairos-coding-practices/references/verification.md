# Kairos verification

## Client

Run from `client/` after installing the locked dependencies with `npm ci` if needed.

```sh
npm run typecheck
npm run format:check
npm run build
```

The build also runs the TypeScript check. For changes to a user workflow, exercise the affected route in the browser and verify its relevant success, empty, and error states.

## Server

Run from `server/`. Use the disposable PostgreSQL database configured as `KAIROS_TEST_DATABASE_URL`. The [backend guide](../../../../server/README.md) explains how to apply migrations to that test database and run the suite.

```sh
uv run --locked pytest -q
```

During iteration, pass the affected test file or use `-k` to select cases. Confirm that database-backed cases ran. Pytest skips them when the test database URL is missing. Use mocked delivery for email tests.

## Diff

Run from the repository root.

```sh
git status --short
git diff --check
git diff --cached --check
```

Review staged and unstaged changes. Review any new untracked files separately because Git diff does not include them.
