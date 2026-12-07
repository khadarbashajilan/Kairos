# Kairos Phase 2 Business Requirements Document

| Document control | Value |
| --- | --- |
| Version | 1.0 |
| Status | Draft for scope approval |
| Baseline | [Phase 1 BRD](../phase1/BRD.md) |
| Product scope | [Kairos BRD](../BRD.md) |

## 1. Objective

Make Kairos easier to open, use, and resume across devices. Users can install Kairos as a progressive web app (PWA), read previously downloaded workspace data offline, and see changes saved online from another device. Google sign-in gives users another way to register or access their workspace.

## 2. Scope and technology

Phase 2 builds on Phase 1 accounts, notes, recurring routines, calendar targets, and date history using React.js, FastAPI, and PostgreSQL. PostgreSQL stores the authoritative workspace. The client stores an account-scoped copy of supported data for offline reading.

**Phase 2 offline mode is read-only.** Creating, editing, deleting, moving targets, and marking items complete or incomplete require a connection and a confirmed server save. Queued offline changes and their reconciliation are outside Phase 2. The broader offline editing requirement remains in the parent BRD.

## 3. Business requirements

### 3.1 Installable PWA

| ID | Requirement |
| --- | --- |
| P2-PWA-01 | A user can install Kairos on a supported browser and device and launch it from the device's app launcher or home screen. The web version remains available through the browser. |
| P2-PWA-02 | After signing in and completing the initial online download, a user can close and relaunch the installed PWA offline and open eligible workspace data. |

### 3.2 Client-side offline reading

| ID | Requirement |
| --- | --- |
| P2-OFF-01 | Users can browse downloaded notes and review downloaded routine schedules, targets, and completion states for dates in the offline coverage window. |
| P2-OFF-02 | Offline views show that the workspace is read-only and when its data last refreshed. A date or record outside offline coverage is shown as unavailable. A downloaded date with no planned items is shown as empty. |
| P2-OFF-03 | Offline write controls are disabled or explain that reconnection is required. If the connection drops during a save, Kairos reports whether the save was confirmed or is still unverified. It checks the server after reconnecting before reporting an unverified save as successful. |
| P2-OFF-04 | Offline data is accessible only within the eligible session for the account that downloaded it. Signing out on the device ends access to that account's offline data and clears its cached workspace data before another account can use the workspace. |

### 3.3 Cross-device sync

| ID | Requirement |
| --- | --- |
| P2-SYNC-01 | Changes saved online to notes, routine schedules, routine completion, and calendar targets become visible on other devices signed in to the same workspace. Sync includes creation, edits, moves, deletions, and completion changes where supported in Phase 1. |
| P2-SYNC-02 | Kairos automatically refreshes workspace data when a user opens or returns to the app online, or when the connection returns. The user can also request a refresh. If a refresh fails, available data remains readable and the app shows that it may be stale. |
| P2-SYNC-03 | Online changes to the same item from two devices follow an agreed conflict policy. If a change cannot be applied, Kairos tells the user and provides a way to recover or retry. |

### 3.4 Google sign-in

| ID | Requirement |
| --- | --- |
| P2-AUTH-01 | A new user can register with Google. A returning user can sign in with the same linked Google account and open the same Kairos workspace. |
| P2-AUTH-02 | A user with an existing Phase 1 account can link Google after proving access to that workspace and authenticating with Google. After linking, signing in with Google opens the existing workspace with its saved data. |
| P2-AUTH-03 | If Google sign-in is canceled or fails, Kairos returns the user to sign-in with clear feedback and preserves their ability to use the Phase 1 sign-in method. An email match alone cannot grant access to or merge an existing workspace. |

### 3.5 UI enhancements

| ID | Requirement |
| --- | --- |
| P2-UI-01 | Today, Notes, Routines, and Calendar use consistent navigation, typography, and controls on supported desktop and mobile screen sizes. The current view and primary actions are easy to identify. |
| P2-UI-02 | Calendar date review clearly shows the selected date, separates one-off targets from scheduled routines, and distinguishes completed from incomplete items with text or icons in addition to color. |
| P2-UI-03 | Loading, empty, offline, and error states use distinct messages. Primary workflows support keyboard navigation, visible focus, and labeled controls. |

## 4. Acceptance criteria

| ID | Scenario | Phase 2 passes when |
| --- | --- | --- |
| P2-AC-01 | Install and relaunch | On a supported mobile device and desktop browser, install Kairos, sign in, and complete the initial download. Close it, disconnect, and relaunch from the installed app icon. |
| P2-AC-02 | Read offline | While offline, open a downloaded note and review a downloaded date that includes a routine and a target. Verify their saved completion states and the last refresh time. Verify that an uncovered date shows unavailable and a covered date with no plan shows empty. |
| P2-AC-03 | Block offline writes and protect stored data | Try to edit a note and complete a target offline. Verify neither change is saved or applied after reconnection. Sign out and confirm the previous workspace's data is inaccessible offline and after signing in as another user. |
| P2-AC-04 | Sync online changes across devices | Sign in to the same workspace on two devices. On the first, edit a note, complete a routine occurrence, move a target, and delete a different target. On the second, return to the app online and verify the new values, date, and deletion. Reopen Calendar offline and verify the refreshed copy. |
| P2-AC-05 | Handle sync disruptions | Interrupt a save and verify the user can tell whether it was confirmed. Interrupt a refresh and verify the app reports potentially stale data and can recover on reconnection. Submit concurrent online edits and verify the agreed conflict policy. |
| P2-AC-06 | Register and return with Google | Register with Google, save a note, sign out, and sign in again with the same Google account on a second device. Verify that the same workspace and note open. |
| P2-AC-07 | Link an existing account | Link Google from an authenticated Phase 1 workspace and verify that subsequent Google sign-in retains its notes and plans. Cancel a separate sign-in attempt and verify that Phase 1 sign-in still works. Verify that an unlinked Google account cannot claim an existing workspace through an email match alone. |
| P2-AC-08 | Review the updated UI | On supported desktop and mobile sizes, navigate between the main views and review a date with targets and routines. On desktop, repeat the primary navigation and date review using the keyboard and verify visible focus. |

## 5. Decisions before implementation

| Area | Decision |
| --- | --- |
| Offline coverage | Confirm how many notes and which past and future dates are downloaded, when the first download is complete, and how the user can verify offline availability. |
| Offline session | Confirm how long a previously authenticated session can read downloaded data and when it must reconnect for verification. |
| Sync behavior | Confirm how quickly devices should refresh, whether an app that stays open must receive automatic updates without user action, and how simultaneous updates and edit-versus-delete conflicts resolve. |
| Google account lifecycle | Confirm whether users can unlink Google and how they regain access if their linked Google account is unavailable. |
| UI and release support | Confirm the screens to redesign, the supported installation and browser matrix, and the release owner and date. |

Phase 2 is ready for sign-off when the release decisions are resolved and all eight acceptance scenarios pass.
