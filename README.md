# Kairos

Task and note app built with React, TypeScript, and Vite. Notes and tasks live in memory for the current tab and reset on reload or close.

The frontend lives in `client/`. The FastAPI backend lives in `server/` and currently provides account registration. See the [backend setup guide](server/README.md) for PostgreSQL, migrations, and tests.

## Run

```bash
cd client
npm install
npm run dev        # http://localhost:5173
npm run typecheck
npm run build
```

## Docs

- [Product BRD](docs/BRD.md)
- [Phase 1 BRD](docs/phase1/BRD.md)
- [Phase 2 BRD](docs/phase2/BRD.md)
- [Phase 3 BRD](docs/phase3/BRD.md)
