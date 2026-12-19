# Phase 1 Today backend agent plan

Deliver the authenticated account's current date and plan. The release check opens Today with a target and an 08:00 routine, completes both, verifies Calendar sees those writes, reopens one item, and advances to an empty day. Covers P1-TODAY-01–03 and the backend portion of P1-AC-08 in the [Phase 1 BRD](BRD.md).

## Proposed API contract

| Method and path | Input | Success |
| --- | --- | --- |
| GET /api/today | Session cookie | 200 with the resolved workspace date and the Calendar date-plan payload |
| PUT /api/targets/{id}/completion | completed boolean | Reuse Calendar's saved target response |
| PUT /api/routines/{id}/occurrences/{date}/completion | completed boolean and displayed occurrence date | Reuse Routines' saved occurrence response |

## Implementation tasks

- [ ] **1. Confirm prerequisites.** Align with the agreed workspace time-zone rule (P1-NFR-03), the shared account dependency from Notes, Calendar's date-plan service, and both completion contracts as they land on phase1. Check the [Today screen](../../client/src/features/today/TodayScreen.tsx) for required response fields.
- [ ] **2. Resolve today once per request.** Read the authenticated workspace's time zone, apply the agreed rule to a testable current instant, and pass that date explicitly to the date-plan operation. Test two accounts on opposite sides of midnight at the same instant. Account for daylight-saving transitions in supported zones.
- [ ] **3. Serve the shared plan.** Add the authenticated read route with Calendar's response model. Include the resolved date even for an empty plan. Verify that Today and Calendar return identical target identities, routine occurrence times, and completion states for that account and date. Avoid separate Today tables or duplicated queries.
- [ ] **4. Verify writes from the displayed day.** Exercise the existing completion endpoints through real sessions. Re-read Today and Calendar after complete, reopen, and replay. Verify that a stale prior-day action after midnight cannot mutate yesterday's history or today's new occurrence. Confirm failures preserve the last committed state.
- [ ] **5. Prove rollover, isolation, and persistence.** Advance a controlled clock across local midnight and issue a fresh GET. Verify the new date and its empty arrays, while Calendar retains yesterday's plan. Test signed-out and foreign-account access, sign-in persistence, and a database read failure. Browser refresh scheduling belongs to frontend integration.
- [ ] **6. Document and verify.** Document the shared response shape, date rule, and completion routes in the [backend guide](../../server/README.md). Run focused integration tests and `uv run --locked pytest -q` on migrated disposable PostgreSQL. Run `git diff --check` and record actual results and any unverified acceptance checks.
