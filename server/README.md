# Kairos API

The backend runs on Python 3.13 and PostgreSQL. Use uv to install the dependencies pinned in `uv.lock`.

From `server/`, copy `.env.example` to `.env` and fill in your PostgreSQL connection details and SMTP configuration. The API and online Alembic commands require `DATABASE_URL`, `SMTP__HOST`, `SMTP__SENDER`, `SMTP__USERNAME`, and `SMTP__PASSWORD`. `SMTP__PORT` defaults to 465. Exported settings take precedence.

```sh
uv sync --locked
uv run --locked alembic upgrade head
./start.sh
```

The API listens on `127.0.0.1:8080` by default. For development, run `./start.sh --reload --reload-dir src`. Apply migrations as a separate deployment step before starting the API. Startup checks database connectivity and requires the database to be at the current Alembic revision.

API connections use a 10-second PostgreSQL statement timeout. Set `DATABASE_STATEMENT_TIMEOUT_MS` to tune it. Alembic uses the database's own timeout settings.

Before exposing registration publicly, configure the reverse proxy to limit request rate, concurrent registration requests, and request-body size.

## Login

`POST /api/auth/login` accepts a JSON email and password and returns the account with an HS256-signed JWT in a secure, `HttpOnly` cookie. The existing PostgreSQL session table stores the token digest for session rotation.

To enable login, set `AUTH_ALLOWED_ORIGIN` to the exact browser origin, including the scheme and any non-default port. Generate `AUTH_JWT_SIGNING_KEY` with `openssl rand -hex 32` and save it in the server's secret configuration. Use the same key across API instances in a deployment. Startup rejects login configuration with a missing key. Requests with a missing or different `Origin` receive `403`. With no configured origin, registration remains available.

Serve the browser app and `/api` over HTTPS on the same origin. Set `AUTH_SESSION_TTL_SECONDS` to change the default seven-day session lifetime. Before exposing login publicly, configure and verify proxy limits for login request rate, concurrency, and request-body size.

## Password reset

Apply the latest migration and configure login with an HTTPS origin to enable password reset. The SMTP relay must support implicit TLS and password authentication. The API and delivery command must use the same database, signing key, and HTTPS `AUTH_ALLOWED_ORIGIN`. Both endpoints require the configured browser `Origin`.

| Endpoint | JSON body | Success |
| --- | --- | --- |
| `POST /api/auth/forgot-password` | `{"email": "user@example.com"}` | `202` with an empty body for any valid email address. |
| `POST /api/auth/reset-password` | `{"token": "<token from reset link>", "password": "<new password>"}` | `204` with an empty body. The token is consumed and the account's stored sessions are revoked. |

The email links to `/reset-password#token=…` on the configured origin. The link expires 30 minutes after the request. Repeat requests during that window leave the original token valid. The browser page still needs to be implemented. It reads the token from the URL fragment and submits it with the new password to the reset API. After a reset, sign in with the new password.

Run this command every minute from `server/` using your scheduler:

```sh
PYTHONPATH=src uv run --locked --no-dev python -m kairos.auth.password_reset_mail
```

Each run processes queued emails until no pending email is available. Each email gets one delivery attempt. If SMTP reports failure, the request is cleared and the user can submit a new one. If the delivery process stops after claiming an email, the request expires at its original 30-minute deadline. Monitor the command's exit status and configure proxy request rate, concurrency, and body-size limits on both endpoints before exposing them publicly.

## Tests

Set `KAIROS_TEST_DATABASE_URL` in the same `server/.env` file to a disposable PostgreSQL database. Pytest reads this key automatically. An exported test URL takes precedence. API tests use dummy SMTP settings and mock email delivery.

From `server/`, apply migrations before the first test run and whenever the schema changes:

```sh
uv run --locked --env-file .env sh -c 'DATABASE_URL="${KAIROS_TEST_DATABASE_URL:?}" alembic upgrade head'
```

Run the tests with:

```sh
uv run --locked pytest -v
```
