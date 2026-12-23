---
name: kairos-new-feature
description: Build a new Kairos client feature the same way as Notes. Use when adding a feature or screen such as Tasks, Schedule, or Calendar to client/src, or when reorganising an existing feature.
---

# Build a new Kairos feature

Notes (`client/src/features/notes`) is the reference. Read it before starting, and copy its patterns rather than its code. This skill covers the order of work and where things go. Follow `kairos-frontend` for code rules, `kairos-layout` and `kairos-typography` for the look, and `kairos-coding-practices` for the API.

## 1. Agree the contract

- Read the server route and its Pydantic schemas first. Do not guess fields. If the endpoint is missing, say so. Never show mock data in its place.
- List the states the screen needs: loading, empty, ready, failed, saving, and signed out.

## 2. Lay out the files

```text
features/<name>/
├── <Name>Page.tsx     route component: joins the hooks and screens
├── api.ts             types, requests, response checks
├── use*.ts, *.css     used by more than one screen of this feature
├── <screen>/          one folder per screen: its components, hooks and CSS
```

- Start flat. Add screen folders once there are two screens with several files each, as in `notes/board` and `notes/open-note`.
- Keep a component's CSS beside it and import it there. If two stylesheets set the same property on one element, import the general one first, as `OpenSticky.tsx` does with `sticky.css`.
- A feature may import from `shared/` and from `features/auth` (`useSession`, `signInPath`). It does not import from any other feature.
- When a second feature needs something from Notes, move it to `shared/` and update Notes. Likely candidates are `loadState.ts` and `useLeaveGuard.ts`. Do not copy it.

## 3. Build it

1. **Requests:** build on `request` in `shared/api/http.ts`. Treat every response as `unknown` and check it in `api.ts`. Pass an `AbortSignal` to reads.
2. **Loading:** use `LoadState`. Cancel the read on unmount, and ignore its result once cancelled. Offer Retry after a failure.
3. **Saving:** block repeat submits, keep the user's input after a failure, and show success only once the server confirms it.
4. **Unsaved work:** use `useLeaveGuard` wherever leaving could lose typing. Clear it before navigating after a save.
5. **Route:** add it to `app/routes.tsx` under `RequireSession`.
6. **Return after sign-in:** link with `signInPath`, and add the new path to the allowed pattern in `destinationFrom`. Both are in `features/auth/returnPath.ts`. Without this, users land on Notes. Keep the pattern strict, because it prevents redirects to other sites.
7. **Landing page:** when the feature ships, change its `availability` in `features/landing/features.ts`.

## 4. Avoid the known gaps in Notes

Check whether Notes still has these problems, and do not repeat them:

- Data stays on screen when another account signs in from a different tab. Reload it when `session.account.id` changes, without discarding unsaved work.
- A request that never finishes blocks navigation. Give saves a time limit. A timed-out save may still have reached the server, so do not retry a create automatically.
- Loading on hover sends a request for every item the pointer crosses. Wait briefly before loading.
- A newly created item can land on a page the user is not looking at. Make sure they can see it.

## 5. Keep it lean

- Export only what another file imports. Add an option or prop only when a caller uses it.
- Give each rule, URL, and limit one home. If the same expression appears twice for the same reason, name it and share it.
- Delete replaced files, styles, and tokens in the same change.
- When only reorganising, keep behaviour and appearance the same, and compare the old and new builds in a browser.

## 6. Finish

- Run `npm run lint` and `npm run build` from `client/`. Lint does not check CSS, so always run the build.
- Test the critical flows: save, failed save, discard, delete, and expired session. If the client has no test runner yet, ask before adding one, and report which flows were only checked by hand.
- Check the page at 320, 390, 768, and 1440 pixels wide, with the keyboard and with touch.
- Update `client/README.md` and any skill whose description of the app is no longer true.
- Report what ran, what did not, and any remaining risk.

## 7. Commit

- Commit only when the user asks.
- **Never put more than 8 files in one commit.** If more are staged, stop and split them. This includes docs, config, and generated files.
- Give each commit one purpose, and order commits so each builds on the ones before it. Type-check each step.
- Stage files by exact name, never with `git add .` or `git add -A`. Compare `git diff --cached --name-only` with what you intended before committing.
- Say what changed in the title, such as `feat(client): add sticky-note board`. In the body, say why, and name anything a reviewer should look at closely.
- For more than one commit, show the user the list of commits and their files first.
