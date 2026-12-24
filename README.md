# Kairos

Productivity workspace for private notes, with tasks and a daily schedule coming soon. Notes are saved to your account.

- `client/`: React, TypeScript and Vite. See the [client guide](client/README.md).
- `server/`: FastAPI and PostgreSQL. See the [backend guide](server/README.md).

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
