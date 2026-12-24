# Kairos web client

React and TypeScript frontend for accounts and private plain-text notes. Install the locked dependencies with `npm ci` in this directory. Use Node 24.

## Docker

`Dockerfile` builds the app and serves it with nginx, which also proxies `/api` using `nginx.conf`. To run it with the backend and database, follow the [Docker steps](../server/README.md#docker).

## Run locally

Start the Kairos API using the server guide. Set its `AUTH_ALLOWED_ORIGIN` to the exact HTTPS origin of the browser app and configure session signing and SMTP on the server. Put the following development settings in `client/.env.local`, pointing to your trusted local certificate and key.

```dotenv
KAIROS_TLS_CERT=/path/to/localhost-cert.pem
KAIROS_TLS_KEY=/path/to/localhost-key.pem
KAIROS_API_TARGET=http://127.0.0.1:8080
```

Run `npm run dev -- --host localhost --port 5173 --strictPort` and open `https://localhost:5173`. Vite proxies relative `/api` requests. For deployment serve `dist/` and proxy `/api` from one HTTPS origin. Configure the host to serve `index.html` for client-side routes, including password-reset links and note deep links.

## Ownership

`src/app` declares routes. Each feature in `src/features` owns its API contracts, pages and CSS. `src/shared/world` holds the 3D planet on the landing page, and loads Three.js only there. `SessionProvider` asks `GET /api/auth/me` who is signed in and shares the answer with every page, and `RequireSession` guards the ones that need an account. The workspace fetches note summaries, the editor owns its draft, and FastAPI owns authentication and saved data. Shared controls adapt Obsidian UI's button, input and textarea to vanilla CSS. Settings prefixed with `KAIROS_` above are development server settings.

## Verification

Run `npm run lint` and `npm run build` to check the source, type-check the client, and build the production bundle.
