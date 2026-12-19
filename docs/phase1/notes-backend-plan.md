# Phase 1 Notes backend agent plan

Deliver the five Notes operations for a signed-in account. The release check is that an account can save two notes, rename and edit one, delete the other, sign in again, and retrieve exactly the surviving note. A second account cannot list, open, change, or delete the first account’s notes. This covers P1-NOTE-01 through P1-NOTE-03 and the Notes portion of P1-AC-01, 02, and 07 in the [Phase 1 BRD](BRD.md).

Work through the unchecked tasks in order. Keep implementation in `server/`. Use the authenticated-account dependency directly in Notes routes. A session-status endpoint, browser integration, and other workspace features are outside this milestone.

## Proposed API contract

| Method and path | Input | Success |
| --- | --- | --- |
| POST /api/notes | JSON with title and text | 201 with the saved note |
| GET /api/notes | Optional limit (default 50, range 1–100) and offset (default 0, nonnegative) | 200 with an array of id and title summaries, oldest first by created_at then id |
| GET /api/notes/{id} | Note UUID | 200 with the saved note |
| PUT /api/notes/{id} | JSON with title and text | 200 with the updated note |
| DELETE /api/notes/{id} | Note UUID | 204 with an empty body |

A saved note contains `id`, `title`, and `text`. Use `text` in the API to match the [existing client contract](../../client/src/data/repos/notesRepo.ts) and map it to the database column `body`. PUT saves the full editor contents and requires an existing note. Titles can repeat. Trim titles and reject blank values. Accept empty note text and preserve internal line breaks. Match the editor’s 2,000 UTF-16 code-unit limit on submitted text before trimming its outer whitespace. Include a non-BMP character in boundary tests because Python and JavaScript count it differently.

## Implementation tasks

- [x] **1. Resolve the account for Notes requests.** Follow the [existing login flow](../../server/src/kairos/auth/service.py). Read its cookie, verify the signed token with the configured algorithm, issuer, audience, expiry and required claims, and require a matching unexpired session digest for the subject account in PostgreSQL. Return 401 for an invalid or revoked session. Apply the existing trusted-origin check to writes. Reads must work without an Origin header. Verified through the Notes router against PostgreSQL.

- [x] **2. Create, list, and open notes.** Register the Notes router and typed schemas. Use the [existing notes table](../../server/migrations/versions/0001_initial_schema.py) and bound SQL parameters. Derive ownership from task 1 and reject extra write fields such as `user_id`. Scope every query by that account. Verify an empty list, two independently readable notes, deterministic pagination, and a 404 for an unknown or foreign note.

- [x] **3. Save edits and delete a note.** Scope UPDATE and DELETE by both account ID and note ID in the statement itself. Keep creation time stable, update `updated_at` on save, and commit each write before reporting success. Return the same 404 for foreign and missing records. Verify renaming, editing text to empty, and deleting just one of two notes. Verify a repeated delete returns 404.

- [x] **4. Prove isolation, persistence, and failed-write behavior.** Add PostgreSQL-backed pytest coverage alongside the [route tests](../../server/tests/api/routes). Exercise the release check above with separate authenticated accounts. Check that missing or untrusted write origins return 403 and invalid input returns 422. Cover blank titles, malformed UUIDs, and note text at and over the limit. Verify denied and invalid writes leave stored data unchanged. Simulate a database write failure and verify a safe 503 and that the last successful version is still readable. Replay a revoked session after logout and after password reset and verify Notes access returns 401.

- [x] **5. Separate Notes database operations from HTTP handling.** Follow the existing Kairos auth package layout. Move the Notes contracts and validators to `kairos/notes/schemas.py` and all five SQLAlchemy Core operations to `kairos/notes/service.py`. Pass the engine and authenticated account ID explicitly. Keep account filters and write transactions inside the service. Keep FastAPI dependencies, HTTP status codes, headers, and error translation in the router. Document the service contracts and run the existing Notes tests before and after extraction to verify the same behavior. See the [FastAPI template CRUD module](https://github.com/fastapi/full-stack-fastapi-template/blob/master/backend/app/crud.py) for a reference.

- [x] **6. Verify and document the API.** Document the five endpoints and their request and response shapes in the [backend guide](../../server/README.md). From `server/`, run the Notes route tests, then `uv run --locked pytest -q` using the migrated disposable database configured by `KAIROS_TEST_DATABASE_URL`. Review the diff and run `git diff --check`. Record the actual test results and any unverified acceptance checks before marking the milestone complete.

Verification for task 6 used the configured disposable PostgreSQL database. The Notes route suite passed all 9 cases, including persistence after signing in again and cross-account isolation. The full backend suite passed all 66 cases. Both staged and unstaged diffs passed `git diff --check`. All backend acceptance checks passed. Browser integration is a separate milestone.
