# Core Features — Noon (`task-mng`)

Canonical scope document. If a feature is not in this file, it is not being built.

> Offline-first task app that runs entirely in the browser. No backend, no account,
> no sync. CSS and visual design are out of scope.

---

## Non-goals

- No new features beyond this document.
- No routing library, no URL state, no deep links.
- No auth, no accounts, no server, no cloud sync.
- No recurring tasks, tags, priorities, subtasks, attachments, or reminders.
- No CSS work beyond what is needed for the app to be usable.
- No third-party state library (Redux, Zustand, etc.) — Dexie + `useLiveQuery` is the store.
- No automated test runner (Vitest, Jest, etc.) — verification is manual.

---

## Tech stack

React 19 + TypeScript, Vite, Dexie (IndexedDB), Zod (backup), vite-plugin-pwa.

---

## Architecture

Pipeline, in one direction only:

```
UI component
   ↓ calls
hook / action
   ↓ calls
repo
   ↓ calls
Dexie (IndexedDB)
   ↑ observed by
useLiveQuery
```

Rules:

1. **Components never import the DB layer.** No `db`, no `Dexie`, no table names in
   `src/features/**` or `src/screens/**`. They call hooks.
2. **Repos own table access.** Only `src/data/repos/**` may touch `db.*` tables.
3. **Hooks own subscription + orchestration.** `useLiveQuery` lives only in hooks.
4. **Features stay independent.** A feature may use `src/shared` and the repos, never
   another feature's internals.
5. **Shared code does not import features.** `src/shared` is a leaf.

---

## Data model

```ts
TimelineTask {
  id: string
  title: string
  notes: string
  dueAt: string          // ISO datetime
  status: 'open' | 'done' // persisted
  completedAt: string | null
  createdAt: string
  updatedAt: string
}

DailyTask {
  id: string
  title: string
  dayKey: string         // 'YYYY-MM-DD', local day
  status: 'open' | 'done'
  completedAt: string | null
  createdAt: string
  updatedAt: string
}

MetaEntry {
  key: string
  value: unknown         // e.g. lastBackupAt (ISO string)
}
```

Dexie database name: `task-mng`, version `1`:

```ts
timelineTasks: 'id, [status+dueAt]'
dailyTasks:    'id, [dayKey+status], status'
meta:          'key'
```

`status` on `timelineTasks` is **persisted** (`open` / `done`). `expired`, `dueToday`
and `upcoming` are **derived** from `status`, `dueAt` and the current time — never stored.

---

## Features

### 1. Daily tasks

These are the simple “do this today” items. You type a title and it belongs only to the
day you created it — not tomorrow, not next week. The list shows today’s items in the
order you added them, and checking something off does not shove it to the bottom; it
stays where it was. You can mark something done, open it again, or delete it. If you
change your mind right after add, check-off, or delete, a short undo message lets you
put things back exactly as they were. Close the tab and come back later: your list is
still there. No account, no sync — it just lives on this device.

**Acceptance:** add → reload → task still there; toggle → counts update; delete → undo
restores it with the same `id` and `createdAt`.

### 2. Deadline tasks

These are tasks with a real due date and time. You create one with a title and when it
is due, then you can edit the title, notes, or deadline whenever plans shift. The app
figures out whether each one is overdue, due today, coming up later, or already done —
you do not pick those labels by hand. The list is grouped that way so urgent work and
later work are easy to tell apart. Items that are close together in time sit visually
tighter than ones weeks apart, so the schedule feels denser near now. You can complete,
delete, or undo those actions, and you can push a deadline forward by one day without
erasing whether it was already finished.

**Derived state**, evaluated in this order:

| State      | Condition                                   |
| ---------- | ------------------------------------------- |
| `done`     | `status === 'done'`                         |
| `expired`  | `dueAt < now`                               |
| `dueToday` | `dueAt < startOfNextDay` (and not expired)  |
| `upcoming` | everything else                             |

- Group the list by that state.
- Vertical gap between adjacent rows scales **logarithmically** with the time delta
  between them, clamped to **6–56 px** — nearer deadlines sit tighter.
- Reschedule shifts `dueAt` forward one day and bumps `updatedAt`; it does not change
  `status` or `completedAt`.

**Acceptance:** a task due 10 minutes ago is `expired`; one due in 2 hours is `dueToday`;
one due next week is `upcoming`; completing it moves it to `done` regardless of `dueAt`.

### 3. Today view

Today is the “what do I need on this day?” screen. It shows the current date and a
quick strip of counts so you see the shape of your workload at a glance. Anything that
already missed its deadline sits in an overdue section of its own. Things still due
today are split into morning, afternoon, and evening based on the time they are due.
Under that is your daily focus list — the same today-only tasks from above — so timed
work and “just get it done today” work share one place. A task due tonight lands in the
evening group; something overdue does not also show under tonight. When the calendar
rolls past midnight with the app open, the day on screen updates with it.

**Acceptance:** a deadline due tonight appears under the correct slot; an overdue one
appears only in the overdue section; the daily list matches the current `dayKey`.

### 4. Timeline view

Timeline lines up every deadline task from earliest to latest so you can see the whole
schedule as a stretch of time. A “Now” marker sits at the current moment, so past and
future are obvious without hunting through clocks. As minutes pass, that marker drifts
between the right neighbours. Finished tasks stay out of the way by default — collapsed
until you open them — so the open plan stays readable. Expanding or collapsing should
not lose your place on the page or wipe any data. This is the same tasks you edit
elsewhere; Timeline is for seeing when things fall, not a second copy of your list.

**Acceptance:** the Now marker sits between the correct neighbours and updates as the
minute clock ticks; collapsing does not lose scroll position or data.

### 5. All tasks view

All tasks is the full inventory when you need to find something fast. One section holds
today’s daily items; another holds every deadline task, whatever state it is in. Older
daily tasks from previous days do not show up in the daily section — that part stays
strictly today. A search box filters both sections as you type, ignoring capital letters,
so you do not need a separate find mode. Clear the search and everything comes back.
Nothing here invents new kinds of tasks; it is for looking across what you already have.
Search only changes what you see — it does not rewrite your saved work.

**Acceptance:** typing filters both sections; clearing restores everything; the Daily
section shows **today only** (not historical daily tasks).

### 6. Overview

Overview is the handful of numbers that tell you how loaded the day is. “Left today”
is open work that still belongs to today. “Due today,” “Upcoming,” and “Expired” match
how deadline tasks are grouped, so the counts and the lists agree. “Completed” is the
big total: everything marked done, including daily tasks from earlier days, so finishing
old leftovers still shows up here. Those numbers should always match what is really
saved — not a stale guess. Tweaking an old daily task should move Completed without
quietly scrambling the other four counts.

| Count       | Definition                                                    |
| ----------- | ------------------------------------------------------------- |
| Left today  | open tasks due or created today and not yet done               |
| Due today   | deadline tasks in `dueToday` state                             |
| Upcoming    | deadline tasks in `upcoming` state                             |
| Expired     | deadline tasks in `expired` state                              |
| Completed   | all `done` tasks — **including daily tasks from every day**    |

**Acceptance:** the Completed number matches a direct count across both tables; adding a
past-day daily task changes Completed but not the other four.

### 7. Backup

Backup is how you take your data with you or recover after a wipe. You export a single
file of your tasks, and you can import that file later. The file has to be the right
shape for this app; if anything is wrong or corrupted, import fails completely and your
current data is left alone — nothing half-applied. Restoring replaces what is on the
device; it does not merge with the old list. After a successful backup, the app
remembers when you last did it, and Settings warns you once that is more than a week
ago. Export, clear everything, then import should bring you back to the same tasks you
started with.

Exact envelope:

```json
{
  "app": "task-mng",
  "formatVersion": 1,
  "exportedAt": "<ISO>",
  "data": {
    "timelineTasks": [],
    "dailyTasks": []
  }
}
```

Rules:

- **Strict validation** with Zod. Reject unknown `app`, unknown `formatVersion`, missing
  or malformed records, and wrong types. Never partially import.
- **Restore replaces, never merges** — clear both tables, then insert.
- Remember the last successful backup in `meta` (`lastBackupAt`) and warn in Settings
  once it is older than 7 days.
- A corrupt file produces a readable error and leaves the database untouched.

**Acceptance:** export → wipe → import restores identical data; hand-corrupt one record →
import fails with a clear message and nothing is deleted.

### 8. Shell / PWA

The shell is the frame around the app: four places you can be — Today, Timeline, All,
and Settings — switched inside the app, not through website links. Refresh always brings
you back to Today. On a wide screen you get a sidebar; on a phone you get a tab bar;
both keep a quick-add control so capturing a task does not depend on where you are. You
can install it and keep using it with no network — reload offline and your data is still
there. If the device cannot save (storage full or blocked), you get a clear failure
screen instead of a blank page. Settings is where backup lives, including the reminder
when a backup is getting old. There are no accounts and no cloud sync in this shell.

- Four views: `View = 'today' | 'timeline' | 'all' | 'settings'`.
- Sidebar on desktop, tab bar on mobile.
- Persistent quick-add button.
- Installable and functional offline via `vite-plugin-pwa`.
- Storage-failure screen when IndexedDB writes fail (quota exceeded / blocked).

**Acceptance:** with the network off, reload still works and data persists; disabling the
service worker or filling storage surfaces the failure screen instead of a blank page.

---

## Undo

Deleting a daily task, deleting a deadline, and completing a task are all undoable.

- Undo is offered in a toast with a short timeout.
- Undo must restore the exact previous record (same `id`, timestamps), not a copy.
- Only the most recent action needs to be undoable.

Implementation approach is not fixed by this document — one toast-mounted snapshot is
sufficient; a soft-delete column is not required.

---

## Shared modules

| Area   | Contents |
| ------ | -------- |
| Clock  | `useNow` (minute tick), `useTodayKey` (day key that rolls over at midnight) |
| Dates  | day keys, DST-safe next-day, `datetime-local` conversion, formatting, relative time |
| Errors | validation helpers, `guardWrite` for quota / storage-full failures |
| Toast  | toast host + undo action |
| UI     | Button, Input, Checkbox, IconButton, Dialog, Skeleton, EmptyState, ToastHost |

---

## Layout (when scaffolded)

```
src/
├── app/          # App, AppShell, view switching
├── data/         # db.ts (Dexie), types.ts, repos/
├── shared/       # dates, clock, errors, toast, ui primitives
├── features/     # daily/, timeline/, overview/, backup/
└── screens/      # Today, Timeline, AllTasks, Settings
```

---

## Done means

- You can explain `title → hook → repo → Dexie → useLiveQuery → row` in two minutes.
- You can change a field end-to-end (type, schema, repo, hook, UI, backup) in under 30 minutes.
- You can answer "why X not Y?" for the architecture choices above.
- You can break something and predict the failure mode before running it.
- Manual checks cover timeline state/grouping/gaps, date helpers, and backup parse errors.
- `typecheck` and `build` are clean.

---

## Open questions

Unresolved deliberately — confirm before implementing, do not guess:

1. Should the backup envelope include `meta`, so `lastBackupAt` survives a restore?
2. Is the Timeline "completed collapsed" state persisted in `meta` or ephemeral per session?
3. Does the Overview "Left today" count open daily tasks from earlier days, or today only?
4. On restore-replaces, should an in-flight undo toast be invalidated?
