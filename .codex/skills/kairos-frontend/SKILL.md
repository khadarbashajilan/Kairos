---
name: kairos-frontend
description: Structure, document, and verify Kairos React code. Use when adding or changing components, hooks, pages, or the 3D scenes in client/src.
---

# Kairos frontend code

## Structure

- Put routes in `app/routes.tsx`, feature code in `features/<name>/`, and code used by more than one feature in `shared/`. Features may import from `shared/`. `shared/` never imports from a feature.
- Give each file one job. Components render, `use*.ts` hooks own state and effects, and `api.ts` owns requests and checks their responses.
- Use `Button` to do something and `ButtonLink` to go somewhere. Use a layout route for a frame that several pages share.
- Read who is signed in with `useSession`. Put pages that need an account under `RequireSession` in `app/routes.tsx`. Never store session data in the browser.
- Use `PageHeader` for the top bar.
- Describe loading with `LoadState` rather than separate loading and error flags.

## Documentation

- Start every module with a one-line `/** */` comment saying what it is for.
- Document exported functions, components, hooks, and any helper whose name does not say everything. Explain why, limits, units, and side effects. Do not restate the code.
- Name constants with a unit or meaning instead of leaving bare numbers.

## 3D scenes

- React code uses `WorldSky` with `WorldStage`, on the landing page only. Only files in `shared/world/scene` import Three.js, and they load through `useScene` so other pages do not download it.
- A new scene describes its objects and movement and passes them to `runScene`, which owns drawing, light, pausing, and clean-up.
- To add a landmark, add its ID to `landmarkIds.ts`, a builder in `scene/landmarks/`, its light in `scene/daylight.ts`, and its sky in `world.css`.
- Keep the pause button, reduced-motion behaviour, and the fallback without WebGL working.

## Verify

Run `npm run lint` and `npm run build` from `client/`. Then check the changed page at 320, 390, 768, and 1440 pixels wide.
