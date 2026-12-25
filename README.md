# Kairos

A personal productivity workspace. Private notes work today. Tasks and a daily schedule are coming soon.

**Live site: <https://kairos-tracker.pages.dev>**

![Kairos landing page](docs/screenshot.png)

## Features

- Notes saved to your account: create, edit and delete
- Sign-up with a 6-digit email verification code
- Sessions that can be revoked, held in a secure `HttpOnly` cookie
- Password reset by email
- Rate limits on the sign-in, sign-up and password reset endpoints

## Architecture

```mermaid
flowchart LR
    U[Browser] --> P["Cloudflare Pages<br>React app and /api function"]
    P --> C["Caddy on EC2"]
    C --> A[FastAPI]
    A --> D[(PostgreSQL)]
    A --> S[SMTP relay]
```

The browser talks to one origin, so the session cookie stays first-party.

## Code

- `client/`: React, TypeScript and Vite. See the [client guide](client/README.md).
- `server/`: FastAPI and PostgreSQL. See the [backend guide](server/README.md).

GitHub Actions runs the backend tests and the client checks on every pull request.

## Run

To run everything in Docker, follow the [Docker steps](server/README.md#docker), then open `http://localhost:8080`.

For development, set up and start the backend first, then add the HTTPS settings from the client guide and run:

```bash
cd client
npm ci
npm run dev -- --host localhost --port 5173 --strictPort   # https://localhost:5173
```

Check the client with `npm run lint` and `npm run build`.

## Docs

- [Product BRD](docs/BRD.md)
- [Phase 1 BRD](docs/phase1/BRD.md)
- [Phase 2 BRD](docs/phase2/BRD.md)
- [Phase 3 BRD](docs/phase3/BRD.md)
