# Kairos API

The backend runs on Python 3.13 and PostgreSQL. Use uv to install the dependencies pinned in `uv.lock`.

From `server/`, copy `.env.example` to `.env` and fill in your PostgreSQL connection details. The API and Alembic read `DATABASE_URL` from `.env` automatically. Exported settings take precedence.

```sh
uv sync --locked
uv run --locked alembic upgrade head
./start.sh
```

The API listens on `127.0.0.1:8080` by default. For development, run `./start.sh --reload --reload-dir src`. Apply migrations as a separate deployment step before starting the API. Startup checks database connectivity and requires the database to be at the current Alembic revision.

API connections use a 10-second PostgreSQL statement timeout. Set `DATABASE_STATEMENT_TIMEOUT_MS` to tune it. Alembic uses the database's own timeout settings.

Before exposing registration publicly, configure the reverse proxy to limit request rate, concurrent registration requests, and request-body size.

## Tests

Set `KAIROS_TEST_DATABASE_URL` in the same `server/.env` file to a disposable PostgreSQL database. Pytest reads this key automatically. An exported test URL takes precedence.

From `server/`, apply migrations before the first test run and whenever the schema changes:

```sh
uv run --locked --env-file .env sh -c 'DATABASE_URL="${KAIROS_TEST_DATABASE_URL:?}" alembic upgrade head'
```

Run the tests with:

```sh
uv run --locked pytest -v
```
