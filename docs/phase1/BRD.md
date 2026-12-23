# Kairos Phase 1 Business Requirements Document

| Document control | Value |
| --- | --- |
| Version | 1.0 |
| Status | Draft for scope approval |
| Parent document | [Kairos Business Requirements Document](../BRD.md) |

## 1. Objective

Give an individual a private workspace to capture notes, plan one-off targets for a date, and track activities that repeat every day. Today shows the current day's plan and progress. In Calendar, the user can pick any date and answer two questions. What did I plan for that day? What did I complete?

## 2. Scope and technology

Phase 1 delivers an online web app with account registration and sign-in, multiple named notes, recurring routines, calendar targets with date-based review, and a dedicated Today view. An authenticated user can reopen their saved workspace after signing in again from a supported browser.

React.js is the frontend, FastAPI is the backend, and PostgreSQL is the persistent data store. Offline editing and reconciliation of offline changes, a dedicated mobile app, reminders, and collaboration are outside this phase. The parent BRD retains the wider product scope.

## 3. Business requirements

### 3.1 Authentication

| ID | Requirement |
| --- | --- |
| P1-AUTH-01 | A user can register, sign in, and sign out of a personal workspace. |
| P1-AUTH-02 | A signed-in user can access and change only their own notes, routines, targets, and date history. |
| P1-AUTH-03 | A signed-out user must sign in to open the workspace. After signing in again, the user can retrieve previously saved data. |

### 3.2 Notes

| ID | Requirement |
| --- | --- |
| P1-NOTE-01 | A user can create multiple named notes and find them in a notes list. |
| P1-NOTE-02 | A user can open, rename, edit, and save any of their notes. |
| P1-NOTE-03 | A user can delete a note independently of their other notes and plans. |

### 3.3 Recurring routines

| ID | Requirement |
| --- | --- |
| P1-RTN-01 | A user can create a routine activity with a title, start date, and scheduled time. It appears once per day from its start date while active. |
| P1-RTN-02 | A user can mark today's routine occurrence complete or reopen it. The completion state applies only to that occurrence. |
| P1-RTN-03 | A user can change the title or time, or end the routine, effective today or on a later date. An ended routine stops appearing from the effective date onward. The plan and completion state for dates before the change remain available in Calendar. |

### 3.4 Calendar targets and date review

| ID | Requirement |
| --- | --- |
| P1-CAL-01 | A user can create a one-off target for today or a future date. Every target has a title and belongs to one date. |
| P1-CAL-02 | A user can edit, move, or delete a target on today's date or a future date, and mark it complete or reopen it. A target that remains open at the end of its planned date stays on that date as incomplete. |
| P1-CAL-03 | A user can select a past, current, or future date and see the targets and scheduled routine occurrences for that date, including completed and incomplete items. The view identifies each item type and shows the scheduled time for routines. |
| P1-CAL-04 | A selected date with no saved targets or scheduled routines shows an empty state. Past dates are available for review and are read-only in Phase 1. |

A target such as “Submit application” appears on one chosen date. A routine such as “Study at 08:00” appears every active day. On a date where both are planned, Calendar shows both and their individual completion states.

### 3.5 Today

| ID | Requirement |
| --- | --- |
| P1-TODAY-01 | A user can open a dedicated Today view that shows the current workspace date, its one-off targets, and its scheduled routine occurrences with their times. Each item shows whether it is complete. |
| P1-TODAY-02 | A user can mark a target or routine occurrence complete or reopen it from Today. Today and Calendar show the same saved completion state for that date. |
| P1-TODAY-03 | The view follows the current workspace date as the day changes. If the current date has no targets or routine occurrences, Today shows an empty state. |

## 4. Quality requirements

| ID | Requirement |
| --- | --- |
| P1-NFR-01 | Enforce workspace ownership on the backend for every read and write. Access to another account's data must be denied even if the user knows the record identifier. |
| P1-NFR-02 | Confirm successful saves only after the server has stored them. If a save fails, tell the user and preserve their unsaved input where they can retry. |
| P1-NFR-03 | Use a consistent calendar date and time reference for Today, routine scheduling, and history. Confirm the workspace time-zone rule before implementation. |

## 5. Acceptance criteria

| ID | Scenario | Phase 1 passes when |
| --- | --- | --- |
| P1-AC-01 | Register, sign in, and sign out | The user opens their workspace after sign-in, loses workspace access after sign-out, and retrieves their data after signing in again. A second account cannot read or modify those records. |
| P1-AC-02 | Manage multiple notes | The user creates two notes, renames and edits one, and deletes the other. Reopening Notes shows the updated note and confirms the deleted note is gone. |
| P1-AC-03 | Track a recurring routine | A routine set to repeat at 08:00 appears on two consecutive days starting today. Completing today's occurrence leaves tomorrow's occurrence incomplete. |
| P1-AC-04 | Change or end a routine | Changing the time from 08:00 to 09:00 affects occurrences from the effective date. Ending the routine removes occurrences from its end date onward. Earlier dates retain their original times and recorded completion states. |
| P1-AC-05 | Plan and update calendar targets | A target appears on its chosen date. Editing or moving it updates the plan, completing and reopening it changes its status, and deleting it removes it from Calendar. |
| P1-AC-06 | Review a specific past date | Selecting a past date shows all targets and routine occurrences for that date, with completed and incomplete items visible. An unfinished target stays on its original date. A date with no plan shows an empty state. |
| P1-AC-07 | Recover from a failed save | A simulated save failure produces a clear error, keeps editable input available for retry, and leaves the last successful save visible after reopening. |
| P1-AC-08 | Work from Today | With a target and routine scheduled for today, verify that both appear with their completion states and that the routine shows its time. Complete each in Today and confirm the same states on that date in Calendar. Reopen one item and verify the change in both places. Advance to a date with no planned items and confirm Today updates to the new date and shows an empty state. |

## 6. Decisions before implementation

| Area | Decision |
| --- | --- |
| Sign-in and recovery | Confirm the sign-in method and whether email verification and account recovery are required for Phase 1. |
| Note format | Use plain text as the Phase 1 planning assumption. Confirm whether rich text is required. |
| Recurrence | Phase 1 assumes routines repeat every day. Confirm whether users also need selected weekdays. |
| Date rules | Confirm the workspace time-zone rule and whether users need to correct completion on past dates. The proposed baseline keeps past dates read-only. |
| Existing data | Decide whether existing browser-local notes and tasks need to carry forward into the account-based workspace. |
| Release support | Confirm supported browsers, the release owner, and the target release date. |

Phase 1 is ready for sign-off when the release decisions are resolved and all eight acceptance scenarios pass.
