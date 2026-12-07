# Kairos Business Requirements Document

| Document control | Value |
| --- | --- |
| Version | 1.1 |
| Status | Draft for stakeholder review |
| Scope | Initial release (MVP) |
| Approval owner, target release date | To be confirmed |

## 1. Business need and objectives

An individual needs to capture notes, decide what to accomplish today, review earlier goals, and keep track of activities scheduled at specific times. Kairos brings those workflows into one personal workspace that stays usable through interruptions in connectivity and is accessible from the user's web and mobile devices.

The release has three business objectives.

1. Let users capture and retrieve personal notes and plan or review a day's work in one workspace.
2. Let users keep working through a loss of connectivity and retain the changes they save.
3. Let users resume work on another supported device without transferring data manually.

The target user is an individual managing their own notes, goals, and routines. The account owner is the business role with access to that workspace.

## 2. Release scope

The MVP includes registration and sign-in, multiple named notes, calendar-based goals and history, time-based routine tracking, offline use, automatic cross-device synchronization, and web and mobile access. Notes, goals, and routines are part of the same personal workspace.

A **goal** is a task associated with a calendar date, such as “Read a book on Monday.” A **routine activity** is associated with a time, such as “Study at 08:00.” A user can review a day's goals and consult their routine schedule as distinct workflows.

AI features, collaboration, analytics features, gamification, subscription billing, and third-party integrations are outside MVP scope. The sign-in method and longer-term business model remain open.

## 3. Functional requirements

All requirements in this section are required for MVP. Section 7 records decisions about their detailed behavior and delivery.

### 3.1 Accounts and personal workspace

| ID | Requirement |
| --- | --- |
| AUTH-01 | A user can register for a personal Kairos account. |
| AUTH-02 | A returning user can sign in on a supported web or mobile device and access their own workspace. |

### 3.2 Notes

| ID | Requirement |
| --- | --- |
| NOTE-01 | A user can create multiple independent notes. |
| NOTE-02 | A user can assign a name to each note and change that name. |
| NOTE-03 | A user can browse their existing notes and open each one. |
| NOTE-04 | A user can edit and save an existing note. |
| NOTE-05 | A user can delete an individual note without affecting their other notes. |

### 3.3 Calendar and goals

| ID | Requirement |
| --- | --- |
| CAL-01 | A user can navigate a calendar and select a date. |
| CAL-02 | A user can create a goal for a calendar date on which planning is supported. Today must support goal creation. |
| CAL-03 | A user can see the goals associated with today's date. |
| CAL-04 | A user can select an earlier date and review the goals saved for that date. |
| CAL-05 | A user can edit an existing goal. |
| CAL-06 | A user can delete an existing goal. |

Each goal belongs to a calendar date. The date used for Today, rules for future and past dates, and what progress information appears in history are release decisions.

### 3.4 Time-based routines

| ID | Requirement |
| --- | --- |
| RTN-01 | A user can record and review activities in a routine that repeats every day. |
| RTN-02 | A user can assign a scheduled time to a routine activity and see that time when reviewing the routine. |

Whether routines repeat, how users edit or delete activities, and whether the tracker records completion or missed activities are release decisions.

### 3.5 Cross-device synchronization

| ID | Requirement |
| --- | --- |
| SYNC-01 | Kairos automatically syncs saved notes, goals, and routine activities, including supported edits and deletions, between devices connected to the same account. |
| SYNC-02 | The user can access the synchronized workspace on supported web and mobile devices without manual export or transfer. |

### 3.6 Offline use

The acceptance baseline assumes that the user has already signed in and opened their workspace online on the device. The supported offline session duration and the behavior after it ends are open decisions.

| ID | Requirement |
| --- | --- |
| OFF-01 | After online setup, the user can open their available workspace data, manage notes and goals, and record or review routine activities when connectivity is unavailable. |
| OFF-02 | Kairos keeps successfully saved offline changes when the app is closed and reopened on the same device. |
| OFF-03 | Kairos automatically attempts to synchronize pending offline changes when connectivity returns and the account session permits sync. |

### 3.7 Platform support

| ID | Requirement |
| --- | --- |
| PLT-01 | The core workspace workflows are available through a supported web browser. |
| PLT-02 | The core workspace workflows are available on supported mobile devices. The delivery format and support list are open decisions. |

## 4. Non-functional requirements

| ID | Area | Requirement |
| --- | --- | --- |
| NFR-01 | Privacy and access control | A user can access only the personal workspace authorized for their account. |
| NFR-02 | Reliability | A connectivity interruption does not discard a confirmed save. When Kairos cannot save a change, the user receives clear feedback. |
| NFR-03 | Usability | Users can reach Notes, Calendar, and Routines from the workspace and tell whether a save succeeded. |
| NFR-04 | Sync consistency | After synchronization and any required conflict resolution, supported devices show the same saved state for the same account. |
| NFR-05 | Offline availability | The core workflows defined in OFF-01 remain usable without connectivity under the agreed offline session conditions. |
| NFR-06 | Responsive use | On supported web and mobile screen sizes, users can read their content and complete the core workflows without controls or content being cut off. |

## 5. Primary user journey

1. Register or sign in and open the personal workspace.
2. Capture a named note and find it again later.
3. Add today's goals, then use Calendar to review the work associated with an earlier date.
4. Record a recurring activity and see its scheduled time.
5. Continue using the workspace when the connection drops. Reopen on the same device and find the changes saved offline.
6. Reconnect and open Kairos on a second device. Confirm that the same account shows the updated notes, goals, and routines.

## 6. MVP acceptance criteria

Run these scenarios on the approved support matrix, with two devices for sync and separate test accounts for access control.

| ID | Covers | Acceptance scenario |
| --- | --- | --- |
| AC-01 | AUTH-01, AUTH-02, NFR-01 | Register, sign in again, and open the same workspace. Sign in using a separate account and verify that it cannot open the first account's data. |
| AC-02 | NOTE-01, NOTE-02 | Create two notes with different names and content. Open the notes list and confirm both are available by name. |
| AC-03 | NOTE-02–05 | Open one note, rename it, edit its text, and reopen the workspace. Verify that its updated name and text persist. Delete the other note and verify that the edited note remains available. |
| AC-04 | CAL-01–03, CAL-05–06 | Create a goal for today and find it in Today's goals and on the corresponding date in Calendar. Edit it and confirm that both views show the edit. Delete it and confirm that both views reflect the deletion. |
| AC-05 | CAL-04 | With a goal saved for an earlier date, navigate to that date and confirm that the goal appears there and is absent from Today's goals. Verify any progress information approved for release. |
| AC-06 | RTN-01, RTN-02 | Record two routine activities at different times. Reopen the routine and verify that each activity retains its assigned time. |
| AC-07 | OFF-01, OFF-02, NFR-02–03, NFR-05 | Open the workspace online, disconnect, create or edit a note and goal, record a routine activity, and view an earlier calendar date. Close and reopen while offline and verify each successful save. Separately trigger a failed save and verify that Kairos communicates the failure. |
| AC-08 | SYNC-01, SYNC-02, OFF-03, NFR-04 | Use the same account on two devices. On device A, go offline, edit an existing note, record a routine activity, and delete a goal already present on both devices. Reconnect and verify that device B receives all three changes without manual transfer and that retrying sync produces no duplicates. Also verify the approved conflict policy using concurrent changes to the same item. |
| AC-09 | PLT-01, PLT-02, NFR-03, NFR-06 | On supported web and mobile devices, sign in, save and reopen a note, add a goal, review calendar history, and view a routine. Verify that navigation and controls are usable at the supported screen sizes. |

MVP sign-off requires resolving the open decisions that affect the release and passing all nine acceptance scenarios. The approval owner and target release date are pending. Post-launch success metrics and targets will be agreed during release planning.

## 7. Open decisions

| Area | Decision to make |
| --- | --- |
| Authentication | Choose the sign-in method, such as email and password or Google sign-in. Define first-time access and offline session expiry. |
| Notes | Choose plain text or rich text. |
| Goals and calendar | Decide how Today is determined across time zones, which past and future dates allow creation or edits, and whether goals support completion status, recurrence, or carryover. |
| Routines | Decide how activities are edited or removed, whether schedules repeat, and whether to record completion or missed activities. Define how scheduled times behave across time zones. |
| Notifications | Decide whether reminders or alerts are required for release or later. |
| Synchronization | Agree on the policy for simultaneous edits and edit-versus-delete conflicts, how users see pending or failed sync, and the expected time for changes to appear after reconnection. |
| Mobile and web support | Choose mobile web, an installable PWA, or a native app, and define supported browsers, operating systems, and screen sizes. |
| Business model | Decide whether Kairos will be free, paid, or subscription-based after the initial release. |
| Technology | Confirm frontend, backend, database, hosting, and offline storage choices in the technical design. |

## 8. Dependencies and release risks

| Dependency or risk | Release consideration |
| --- | --- |
| Initial setup and reconnection | Registration, initial workspace setup, and cross-device synchronization depend on connectivity. Offline acceptance starts after setup. |
| Changes waiting on one device | Pending changes depend on the original device retaining its local data until they sync. Data recovery expectations and user messaging need agreement. |
| Conflicting offline edits | The chosen policy determines what users see when devices change the same item before syncing. Acceptance requires an agreed outcome for these cases. |
| Web and mobile support | Offline availability and local data retention must be verified on the approved device and browser combinations. |

## 9. Follow-on specifications

Use the approved BRD to write the Software Requirements Specification and implementation plan. Document architecture, database schema, API design, and platform decisions in the technical specifications.
