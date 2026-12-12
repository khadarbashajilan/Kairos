# Kairos API

The backend runs on Python 3.13 and PostgreSQL. Use uv to install the dependencies pinned in `uv.lock`.

From `server/`, set `DATABASE_URL` in the environment or copy `.env.example` to `.env.local` and fill in your PostgreSQL connection details.

```sh
uv sync --locked
uv run --locked alembic upgrade head
./start.sh
```

The API listens on `127.0.0.1:8080` by default. For development, run `./start.sh --reload --reload-dir src`. Apply migrations as a separate deployment step before starting the API. Startup checks database connectivity and requires the database to be at the current Alembic revision.

API connections use a 10-second PostgreSQL statement timeout. Set `DATABASE_STATEMENT_TIMEOUT_MS` to tune it. Alembic uses the database's own timeout settings.

Before exposing registration publicly, configure the reverse proxy to limit request rate, concurrent registration requests, and request-body size.

## Tests

Use a disposable PostgreSQL database. From `server/`, set `KAIROS_TEST_DATABASE_URL` to that database and run:

```sh
DATABASE_URL="$KAIROS_TEST_DATABASE_URL" uv run --locked alembic upgrade head
PYTHONPATH=src uv run --locked python -m unittest discover -s tests -v
```
