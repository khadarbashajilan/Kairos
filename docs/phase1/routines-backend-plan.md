# Phase 1 Routines backend agent plan

Deliver daily routines for one signed-in account. The release check starts with an 08:00 routine on two consecutive days. Complete the first occurrence, change the time to 09:00 effective on the second day, then end the routine on the third. Calendar must still be able to reconstruct each earlier schedule and completion. Covers P1-RTN-01–03 and P1-AC-03–04 in the [Phase 1 BRD](BRD.md).

## Proposed API contract

| Method and path | Input | Success |
| --- | --- | --- |
| POST /api/routines | title, effective_from, start_time, end_time | 201 with routine identity and initial schedule |
| GET /api/routines | Bounded pagination | 200 with owned routine summaries in stable order |
| PUT /api/routines/{id}/schedules/{date} | title, start_time, end_time | 200 with the schedule effective on that date |
| PUT /api/routines/{id}/end | ends_on, the first inactive date | 200 with the saved end date |
| PUT /api/routines/{id}/occurrences/{date}/completion | completed boolean | 200 with occurrence date and saved state |

## Implementation tasks

- [ ] **1. Agree on dates and dependencies.** Confirm the workspace time-zone rule (P1-NFR-03) and daily recurrence. Reconcile the BRD's scheduled time with the start/end pair required by the [existing schema](../../server/migrations/versions/0001_initial_schema.py) and [client repository](../../client/src/data/repos/routinesRepo.ts). Integrate the shared account and write-origin dependency from Notes when available on phase1.
- [ ] **2. Create and list routines.** Add typed contracts and an account-scoped service. Commit the routine and first schedule together. Validate title, date and same-day time range. Verify that a failed schedule insert leaves no routine and that a second account's list is empty.
- [ ] **3. Version schedules and end dates.** Resolve an occurrence using the latest schedule effective on or before the requested date, excluding dates on or after ends_on. Provide this date lookup to Calendar. Support changes effective today or later. Define how same-date replacement and already-planned future revisions interact. Serialize competing schedule/end writes for an owned routine and preserve earlier history.
- [ ] **4. Complete or reopen today's occurrence.** Check ownership, activity, and workspace date in the write operation. Use the existing routine/date completion key. Replaying the same desired state must preserve a single effect. Verify that tomorrow remains open and that a date before creation or after ending cannot acquire a completion.
- [ ] **5. Prove persistence and access boundaries.** Run the release scenario against migrated disposable PostgreSQL. Cover midnight, invalid ranges, retries, competing end/completion writes, revoked sessions, foreign IDs, rejected origins, and rollback. Re-read committed state after denial or failure and after signing in again.
- [ ] **6. Document and verify.** Record payloads, date rules, status codes, and history examples in the [backend guide](../../server/README.md). Run focused route tests and the full backend suite with `uv run --locked pytest -q`. Run `git diff --check` and record actual results and unverified risks.
