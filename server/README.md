# Kairos API

The backend runs on Python 3.13 and PostgreSQL. Use uv to install the dependencies pinned in `uv.lock`.

From `server/`, set `DATABASE_URL` in the environment or in `.env.local`. Use a PostgreSQL URL such as `postgresql+psycopg://user:password@127.0.0.1:5432/kairos`.

```sh
uv sync --locked
uv run --locked alembic upgrade head
./start.sh
```

The API listens on `127.0.0.1:8080` by default. For development, run `./start.sh --reload --reload-dir src`. Apply migrations as a separate deployment step before starting the API. Startup checks database connectivity and requires the database to be at the current Alembic revision.

Registration defaults to 10 requests per minute per client IP and two concurrent registration operations per worker. Set `REGISTRATION_REQUESTS_PER_MINUTE` and `REGISTRATION_CONCURRENCY` to tune those limits. Rate-limited requests return `429` and requests that hit the concurrency limit return `503`. Both responses include `Retry-After`. For multiple workers or replicas, enforce a shared registration limit at the reverse proxy. If using forwarded client addresses, set Uvicorn's `--forwarded-allow-ips` to the trusted proxy addresses.

## Tests

Use a disposable PostgreSQL database. From `server/`, set `KAIROS_TEST_DATABASE_URL` to that database and run:

```sh
DATABASE_URL="$KAIROS_TEST_DATABASE_URL" uv run --locked alembic upgrade head
PYTHONPATH=src uv run --locked python -m unittest discover -s tests -v
```
