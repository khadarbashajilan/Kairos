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

Before exposing registration publicly, configure the reverse proxy to limit concurrent requests and request-body size. Request rates are [limited by the API](#rate-limits).

## Code layout

| Path | What belongs here |
| --- | --- |
| `src/app.py` | FastAPI entry point, startup, shutdown, and exception handler registration. |
| `src/kairos/api/router.py` | Route groups, shared URL prefixes, and OpenAPI tags. |
| `src/kairos/api/routes/` | HTTP handlers for health, accounts, sessions, password recovery, and notes. |
| `src/kairos/api/dependencies.py` | Request access to application resources and trusted-origin checks. |
| `src/kairos/auth/` | Account schemas, authentication transactions, password recovery, and SMTP delivery. |
| `src/kairos/notes/` | Note schemas, editor input validation, and account-scoped database operations. |
| `tests/api/routes/` | HTTP behavior grouped by endpoint or workflow. |
| `tests/core/` | Configuration, startup, and database connection behavior. |
| `tests/utils/` | Helpers shared across test modules. Pytest discovers shared fixtures in `tests/conftest.py`. |

Run a single group from `server/` with, for example, `uv run --locked pytest tests/api/routes`.

## Docker

The `compose.yaml` in the project root runs the whole app: `db` (PostgreSQL), `migrate` (applies Alembic migrations, then exits), `api` and `web` (the built client behind nginx).

1. In `server/.env`, set `POSTGRES_PASSWORD`, `AUTH_JWT_SIGNING_KEY` and the `SMTP__*` settings. Generate both secrets with `openssl rand -hex 32`.
2. Create the database volume once with `docker volume create kairos-postgres-data`. Skip this if it already exists, and set `POSTGRES_PASSWORD` to that database's password.
3. From the project root, start everything.

   ```sh
   docker compose --env-file server/.env up -d --build
   ```

4. Open `http://localhost:8080`.

Compose sets `DATABASE_URL` and `AUTH_ALLOWED_ORIGIN` itself, replacing the values in `server/.env`. PostgreSQL also listens on `127.0.0.1:5432` for running the backend and tests outside Docker. Change the ports with `KAIROS_PORT` and `KAIROS_DB_PORT`.

Run `docker compose --env-file server/.env logs -f api` to follow the logs, and replace `logs -f api` with `down` to stop. The volume is external, so `down` never deletes your data. Never run two PostgreSQL containers on the same volume.

## Rate limits

The API counts attempts in memory and answers `429` with `Retry-After`, however the frontend is hosted. This assumes one API process: counts reset on restart, and several processes or servers would each count separately.

| Endpoints | Per client address | Per email |
| --- | --- | --- |
| login, verify-email, resend-code (shared) | 10 a minute | 10 in 15 minutes |
| register | 5 a minute | |
| forgot-password | 5 a minute | |
| reset-password | 10 a minute | |

The email limit means someone else can block your sign-in for up to 15 minutes. Behind a proxy, set `FORWARDED_ALLOW_IPS` to the proxy's address and have it send `X-Forwarded-For`, or all visitors share one limit. In Docker, nginx does this and also answers `413` for bodies over 64 KB.

## Email verification

New accounts must verify their email before signing in. `POST /api/auth/register` now needs the browser `Origin`, login configuration and a working SMTP relay, and emails a 6-digit code.

| Endpoint | JSON body | Success |
| --- | --- | --- |
| `POST /api/auth/verify-email` | `email`, `password`, `code` | `204` |
| `POST /api/auth/resend-code` | `email`, `password` | `202` |

A code works for 10 minutes and allows five tries. A new one replaces it, at most once a minute and five times in 24 hours (`429` otherwise). Login with correct credentials on an unverified account returns `403`. A completed password reset also verifies the account. Accounts created before this migration count as verified.

## Login

`POST /api/auth/login` accepts a JSON email and password and returns the account with an HS256-signed JWT in a secure, `HttpOnly` cookie. The existing PostgreSQL session table stores the token digest for session rotation. Each successful login also deletes that account's expired sessions.

To enable login, set `AUTH_ALLOWED_ORIGIN` to the exact browser origin, including the scheme and any non-default port. Generate `AUTH_JWT_SIGNING_KEY` with `openssl rand -hex 32` and save it in the server's secret configuration. Use the same key across API instances in a deployment. Startup rejects login configuration with a missing key. Requests with a missing or different `Origin` receive `403`. With no configured origin, registration returns `503`.

Serve the browser app and `/api` over HTTPS on the same origin. For local use, plain HTTP is accepted only when the host is `localhost`, such as `http://localhost:8080`. Set `AUTH_SESSION_TTL_SECONDS` to change the default seven-day session lifetime. Before exposing login publicly, configure and verify proxy limits for concurrency and request-body size.

## Logout

`GET /api/auth/me` returns the signed-in account in the same form as login, or `401` when the session is missing, expired, or revoked.

`POST /api/auth/logout` takes no body and requires the same browser `Origin` as login. It revokes the session identified by the request cookie, expires that cookie, and returns `204 No Content`. Other sessions stay active. Requests with a missing or already revoked cookie also receive `204`. If revocation fails, the API keeps the cookie available for retry. Database availability failures return `503`. Unexpected database errors return `500`.

## Password reset

Apply the latest migration and configure login with an HTTPS origin, or `http://localhost` for local use, to enable password reset. The SMTP relay must support implicit TLS and password authentication. Both endpoints require the configured browser `Origin`.

| Endpoint | JSON body | Success |
| --- | --- | --- |
| `POST /api/auth/forgot-password` | `{"email": "user@example.com"}` | `202` with an empty body for any valid email address. |
| `POST /api/auth/reset-password` | `{"token": "<token from reset link>", "password": "<new password>"}` | `204` with an empty body. The token is consumed and the account's stored sessions are revoked. |

The email links to `/reset-password#token=…` on the configured origin. The link expires 30 minutes after the request. Repeat requests during that window leave the original token valid. The browser page reads the token from the URL fragment and submits it with the new password to the reset API. After a reset, sign in with the new password.

The API sends eligible reset emails during the request, after committing the token. SMTP failures are logged by error type and release the token so the user can retry. The public response stays generic. Requests that contact SMTP can take longer than those for unknown addresses. Configure proxy concurrency and body-size limits before public deployment.

If delivery is interrupted after the new API commits a token, the user may need to wait for the 30-minute expiry before trying again.

## Notes

All five endpoints use the session cookie issued by login. The session determines which account owns the notes. POST, PUT, and DELETE also require an `Origin` header matching `AUTH_ALLOWED_ORIGIN`. GET requests can omit it.

| Endpoint | Request | Success |
| --- | --- | --- |
| `POST /api/notes` | JSON with `title` and `text` | `201` with the saved note, including its new UUID |
| `GET /api/notes` | Optional `limit` and `offset` query parameters | `200` with an array of summaries containing `id`, `title`, and `preview`, the first 240 characters of the text. An empty page returns `[]`. |
| `GET /api/notes/{id}` | Note UUID in the path | `200` with the saved note |
| `PUT /api/notes/{id}` | Note UUID and JSON with both `title` and `text` | `200` with the saved note after replacing both fields |
| `DELETE /api/notes/{id}` | Note UUID in the path | `204` with an empty body |

For example, posting `{"title":" Reading ","text":"Chapter 1\nChapter 2"}` returns a saved note like this one.

```json
{"id":"dc8c7fb5-ad82-4f49-ab3e-041b6a3951ab","title":"Reading","text":"Chapter 1\nChapter 2"}
```

Both input fields must be strings. Extra fields are rejected. Titles must contain a non-whitespace character and may repeat. Text may be empty and may contain up to 2,000 UTF-16 code units before trimming. The API trims outer whitespace from both fields and preserves internal line breaks.

The list is ordered by creation time, oldest first, with UUID as the tie-breaker. Editing a note preserves its place in the list. `limit` defaults to 50 and accepts 1–100. `offset` defaults to 0 and accepts integers from 0 through 2⁶³ − 1.

A write with a missing or untrusted origin returns `403`. A request that passes the origin check but lacks a valid session returns `401`, as does an unauthenticated read. Opening, updating, or deleting a missing or foreign note returns `404`, including a repeat delete. Invalid fields, malformed UUIDs, and out-of-range pagination return `422`. Database availability failures return `503`. Unexpected database errors return `500`.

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

## Today and Calendar

`GET /api/today` resolves the date using the signed-in account's registered IANA time zone and the current instant. Each request resolves the date afresh. `GET /api/calendar/{date}` accepts a selected ISO date. Both require a session cookie and return the same plan for the same account and day. An empty plan has the shape `{"date":"2026-03-08","targets":[],"routine_occurrences":[]}`.

Targets include `id`, `title`, `scheduled_on`, and `completed`. Occurrences include `routine_id`, `date`, `title`, local `start_time` and `end_time`, and `completed`. The latest schedule effective on the selected date applies until the routine's exclusive end date.

Send `{"completed":true}` to complete or `{"completed":false}` to reopen. Both writes require the session and trusted Origin and return the saved item. Replaying a successful write preserves its completion state.

- `PUT /api/targets/{id}/completion` accepts targets scheduled for today or later.
- `PUT /api/routines/{id}/occurrences/{date}/completion` accepts only an active occurrence on the workspace's current date. Use the date displayed in the plan.

Missing and foreign items return 404. Attempts to change a read-only date return 409. After midnight, fetch Today again to load the new date.
