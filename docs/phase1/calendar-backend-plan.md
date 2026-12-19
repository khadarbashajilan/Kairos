# Phase 1 Calendar backend agent plan

Deliver one-off targets and an account-scoped plan for any selected date. The release check creates and moves a target, completes and reopens it, and reads a date containing both a target and a routine. After the day rolls over, an unfinished target remains on its original date and history is read-only. Covers P1-CAL-01–04 and P1-AC-05–07 in the [Phase 1 BRD](BRD.md).

## Proposed API contract

| Method and path | Input | Success |
| --- | --- | --- |
| POST /api/targets | title and scheduled_on | 201 with saved target |
| PATCH /api/targets/{id} | title or scheduled_on, or both | 200 with updated target |
| PUT /api/targets/{id}/completion | completed boolean | 200 with saved target state |
| DELETE /api/targets/{id} | Owned target UUID | 204 with empty body |
| GET /api/calendar/{date} | Workspace date in YYYY-MM-DD form | 200 with date, targets and routine occurrences, including empty arrays |

## Implementation tasks

- [ ] **1. Align contracts and dependencies.** Compare the [client task repository](../../client/src/data/repos/tasksRepo.ts) with the [tasks table](../../server/migrations/versions/0001_initial_schema.py). Map API targets to tasks. Reuse Notes authentication and the confirmed workspace date rule from Routines when integrated into phase1. Target CRUD can proceed ahead of the routine date lookup.
- [ ] **2. Create, edit, move, and remove targets.** Keep HTTP validation in the router/schemas and account-scoped SQL in the service. Reject blank titles, empty patches, past destinations and changes to targets already in the past. Guard the stored source date and ownership during mutation. A move must remove the target from the old date and expose it once on the new date.
- [ ] **3. Persist desired completion state.** Map complete/reopen to completed_at for editable targets. Verify repeated writes, concurrent move/completion, and the past-date boundary without resurrecting deleted rows or moving unfinished targets automatically.
- [ ] **4. Assemble the selected date.** Return independently identifiable targets and routine occurrences with titles and completion state, plus times and routine identity for occurrences. Consume the effective-date lookup from Routines. Use deterministic ordering and account filtering across all reads. Expose the same date-plan operation to Today. Verify past schedules, mixed days and empty days.
- [ ] **5. Exercise the release scenario on PostgreSQL.** Test past, current and future dates, authorized and foreign reads/writes, invalid dates, missing origin, and revoked sessions. Confirm move, delete, sign-in persistence, and unchanged committed state after rejected or failed writes. Cover a date boundary in the agreed workspace zone.
- [ ] **6. Document and verify.** Add JSON examples for mixed and empty dates and document write errors in the [backend guide](../../server/README.md). Run focused route tests, then `uv run --locked pytest -q` against migrated disposable PostgreSQL and `git diff --check`. Record actual results and remaining gaps.
