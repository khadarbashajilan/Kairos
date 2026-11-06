# Kairos — Ownership Doc

How this codebase actually works, why it is shaped this way, and how to change it
without breaking it. Scope lives in [`.opencode/docs/core_features.md`](../.opencode/docs/core_features.md);
this file is the *implementation* companion.

**Snapshot:** 12 source files, 388 lines of TS/TSX. Two features' worth of scaffolding
plus **feature 1 (daily tasks) built end to end**. Features 2–8 are not implemented.

Every claim below carries a `file:line`. If a line number drifts after an edit, the
symbol name is authoritative.

---

## 1. Status snapshot

| # | Feature | State | Where |
|---|---------|-------|-------|
| 1 | Daily tasks | **built** | `src/features/daily/` |
| 2 | Deadline tasks | not built | — |
| 3 | Today view | partial — date + daily list only; no slots, no overdue section | `src/screens/TodayScreen.tsx` |
| 4 | Timeline view | not built — placeholder text | `src/app/App.tsx:31` |
| 5 | All tasks view | not built — placeholder text | `src/app/App.tsx:31` |
| 6 | Overview counts | not built | — |
| 7 | Backup / import | not built — `zod` installed, unused | — |
| 8 | Shell / PWA | partial — 4-tab shell, no offline, no install | `src/app/App.tsx` |

Stack as installed: React 19.3.1, Dexie 4.4.7, dexie-react-hooks 4.4.0, zod 4.6.7
(unused), Vite 8.3.6, TypeScript 7.0.2, Node 24. No router, no state library, no test runner.

---

## 2. Run & verify

```bash
npm run dev        # vite, http://localhost:5173
npm run typecheck  # tsc --noEmit
npm run build      # typecheck, then vite build → dist/
npm run preview    # serve dist/
```

`build` runs `tsc --noEmit` **first** (see `package.json`), so a type error fails the
build instead of shipping.

Where the data lives: DevTools → **Application → IndexedDB → `kairos` → `dailyTasks`**.
Rows stay after reload; deleting the database in DevTools is the fastest reset.

Where failures show: the terminal (Vite/tsc) and the app's toast. There is **no**
storage-failure screen yet — that is feature 8.

---

## 3. The pipeline

One direction down, one subscription back up. Nothing else is allowed.

```
DailyList.tsx ──submit──▶ useDailyTasks.ts ──▶ guardWrite ──▶ dailyTasksRepo.ts ──▶ db.dailyTasks
     ▲                                                                                    │
     │                                                                             IndexedDB 'kairos'
     │                                                                                    │
     └────────── useLiveQuery (useDailyTasks.ts:15) ◀──── change notification ◀───────────┘
```

Concretely: `DailyList` never touches storage. It gets `{ tasks, add, toggle, remove }`
from `useDailyTasks` (`useDailyTasks.ts:51`). The hook owns the `useLiveQuery`
subscription and calls the repo. The repo is the only module that names `db.dailyTasks`.
Dexie fires a change notification on every write, `useLiveQuery` re-runs its querier,
and React re-renders with fresh rows — no manual refetch, no cache invalidation code.

---

## 4. Guardrails you can run

These five commands *are* the architecture rules. Green means the boundary holds.

```bash
# 1. Components never import the DB layer
grep -rn "data/db" src/features src/screens src/app     # expect: no output

# 2. Only repos name db.*
grep -rn "db\." src --include='*.ts*' | grep -v '^src/data/'   # expect: no output

# 3. useLiveQuery lives only in hooks
grep -rn "useLiveQuery" src                              # expect: 2 lines, both in useDailyTasks.ts (import + call at :15)

# 4. Features never import another feature
grep -rn "features/" src/features                        # expect: no output

# 5. shared is a leaf
grep -rn "features/\|data/" src/shared                   # expect: no output
```

Rule 4 has one legal exception in the other direction: screens and app **may** import
features (`screens/TodayScreen.tsx:1`).

---

## 5. File map

| File | Lines | Responsibility | Breaks if deleted |
|---|---|---|---|
| `src/main.tsx` | 13 | React root, mounts `<ToastProvider><App/></ToastProvider>` | nothing renders |
| `src/app/App.tsx` | 35 | `View` union + `useState` view switch; 4-tab shell | no navigation |
| `src/screens/TodayScreen.tsx` | 13 | reads `useTodayKey()`, renders `DailyList` | Today tab blank |
| `src/features/daily/DailyList.tsx` | 58 | form, counts, rows, checkbox/delete wiring | no UI for daily tasks |
| `src/features/daily/useDailyTasks.ts` | 52 | live query + add/toggle/remove + undo capture | UI loses all actions |
| `src/data/repos/dailyTasksRepo.ts` | 46 | all `db.dailyTasks` access | nothing can read/write |
| `src/data/db.ts` | 19 | Dexie class, `kairos` v1 schema | app cannot open the DB |
| `src/data/types.ts` | 27 | `TaskStatus`, `TimelineTask`, `DailyTask`, `MetaEntry` | no shared types |
| `src/shared/clock/useTodayKey.ts` | 21 | today's key, rolls over at midnight | app stuck on a past day |
| `src/shared/dates/dayKey.ts` | 13 | `dayKeyOf`, `startOfNextDay` | rollover + tests break |
| `src/shared/errors/guardWrite.ts` | 16 | wraps writes, normalizes failures | quota errors go unhandled |
| `src/shared/toast/ToastProvider.tsx` | 75 | context, single toast slot, undo button | no undo |

Dependency direction, enforced by eye (and by §4):

```
app → screens → features → data (+ shared)
shared → (nothing in this project)
```

---

## 6. Data model

`src/data/types.ts`

```ts
interface DailyTask {
  id: string            // crypto.randomUUID(), stable across undo
  title: string         // trimmed at creation, never re-trimmed on edit
  dayKey: string        // 'YYYY-MM-DD', LOCAL day, frozen at creation
  status: 'open' | 'done'
  completedAt: string | null
  createdAt: string     // ISO — the sort key
  updatedAt: string     // ISO — bumped on every mutation
}
```

Why each field:

- **`dayKey` is denormalized on purpose.** A task belongs to the day it was created and
  never migrates. Storing it beats deriving from `createdAt`, because the day is a
  *domain* fact, not a timestamp conversion.
- **`status` is persisted**, unlike the timeline's `expired`/`dueToday`/`upcoming`,
  which are derived from `status + dueAt + now` every render. Daily tasks have no
  second axis to derive from.
- **`createdAt` is immutable** and is the sort key; `updatedAt` changes. Undo restores
  both by writing the whole record back.
- **`completedAt` is independent of `status`** so an undo can put back the exact prior
  pair, and so a future "reopened" history is possible without a schema change.

### Dexie schema — `src/data/db.ts:10-16`

```ts
super('kairos')
this.version(1).stores({
  timelineTasks: 'id, [status+dueAt]',
  dailyTasks:    'id, [dayKey+status], status',
  meta:          'key',
})
```

- Database name is **`kairos`**; renaming it orphans all existing rows.
- `[dayKey+status]` is a **compound** index. `listDailyTasksByDay` reads it as a range:
  `between([dayKey, Dexie.minKey], [dayKey, Dexie.maxKey])`
  (`dailyTasksRepo.ts:8-11`) — that is "every status for this day", without a second
  index on `dayKey` alone. `Dexie.minKey`/`maxKey` are numeric sentinels; do not replace
  them with `''`/`'\uffff'`.
- Secondary `status` index exists for feature 6's "Completed" count across all days.
- `timelineTasks` and `meta` are created now but unused — version 1 is written once so
  features 2/7 do not need a migration.

---

## 7. Traced flows

### 7.1 Add

| # | Where | What | Value |
|---|---|---|---|
| 1 | `DailyList.tsx:9-15` | submit → trim → reject empty → clear input → `void add(value)` | `'buy milk'` |
| 2 | `useDailyTasks.ts:27-35` | `guardWrite(() => addDailyTask(title, dayKey))` | — |
| 3 | `dailyTasksRepo.ts:17-30` | build record: `crypto.randomUUID()`, ISO `ts` for both timestamps, `status:'open'` | `DailyTask` |
| 4 | `dailyTasksRepo.ts:28` | `db.dailyTasks.add(task)` | row |
| 5 | `useDailyTasks.ts:15` | Dexie notifies → `listDailyTasksByDay(dayKey)` re-runs | `DailyTask[]` |
| 6 | `dailyTasksRepo.ts:12-14` | sort `createdAt`, tie-break `id` | ordered rows |
| 7 | `DailyList.tsx:39-53` | map → `<li>`; strikethrough class when `done` | DOM |
| 8 | `useDailyTasks.ts:31` | toast `'Task added'`, undo = `deleteDailyTask(task.id)` | toast |

### 7.2 Toggle (complete / reopen)

1. `DailyList.tsx:45` → `toggle(task)`.
2. `useDailyTasks.ts:38-39`: `done = task.status !== 'done'`; **snapshot first**
   `previous = { ...task }` — before any await, so the original is intact.
3. `setDailyTaskDone(id, done)` → `dailyTasksRepo.ts:32-38`: `status`, `completedAt`
   (`now` or `null`), `updatedAt` in one `update()`.
4. Undo action = `putDailyTask(previous)` → restores status, `completedAt`, `updatedAt`
   as a whole record.

### 7.3 Delete → undo

1. `DailyList.tsx:49` → `remove(task)`.
2. `useDailyTasks.ts:45-49` → `deleteDailyTask(id)`.
3. On success, toast carries the **whole record object** already in memory.
4. Undo → `db.dailyTasks.put(task)` → same `id`, same `createdAt`, same `updatedAt`.

The snapshot is a plain object reference, not a reconstruction, which is why the spec's
"restore the exact previous record" holds without a soft-delete column.

### 7.4 Add → undo

`useDailyTasks.ts:31` — undo deletes the id that was just created. There is nothing to
restore, so this undo is a *delete*, not a re-insert. Correct by construction.

---

## 8. Undo mechanics

`src/shared/toast/ToastProvider.tsx`

- One slot only: `show()` replaces the current toast (`:41-45`). Two quick actions = the
  earlier undo is gone. Spec allows this ("only the most recent action needs to be undoable").
- 5 000 ms timeout (`:44`); `dismiss()` clears the timer and the slot (`:36-39`).
- The undo closure is stored *in the toast state* (`:26-30`), so the button can call it
  without the hook knowing about the toast again.
- Pressing Undo runs `void toast.undo?.()` then dismisses (`:60-63`). The action is not
  awaited — it is fire-and-forget, so an undo write failure is currently **silent**.
  Acceptable for feature 1; revisit when `guardWrite` gets a failure surface (feature 8).
- Undo writes are **not** wrapped in `guardWrite` (`useDailyTasks.ts:31,41,47`). Known gap.
- Undo after a restore-replace (feature 7) is unresolved — spec open question 4.

What undo is *not*: it is not history, not multi-level, not persisted. Reload the page
and the toast is gone.

---

## 9. Day boundary

`src/shared/clock/useTodayKey.ts`

```ts
const [dayKey, setDayKey] = useState(() => dayKeyOf(new Date()))   // :5
// :8-19
const ms = startOfNextDay(new Date()).getTime() - Date.now()
timer = window.setTimeout(() => { setDayKey(dayKeyOf(new Date())); schedule() }, Math.max(ms, 1000))
```

- `dayKeyOf` uses **local** `getFullYear/getMonth/getDate` (`dayKey.ts:1-6`), never
  `toISOString()` — that would shift the day for anyone east/west of UTC.
- `startOfNextDay` clones, `setDate(+1)`, then `setHours(0,0,0,0)` (`dayKey.ts:8-13`).
  Doing it this way is DST-safe; `+86_400_000` is not.
- The timer self-reschedules so a long-lived tab keeps rolling over.
- Rollover propagates because `dayKey` is a `useLiveQuery` dependency
  (`useDailyTasks.ts:15`): new key → new query → new rows. Nothing is mutated.
- Edge: a backgrounded tab has its timers throttled. On wake the overdue timer fires
  almost immediately — the display can be stale for a moment, never wrong after it fires.
- `Math.max(ms, 1000)` guards against a negative/zero delay causing a tight loop.

---

## 10. Error path

`src/shared/errors/guardWrite.ts`

- `guardWrite(fn)` awaits `fn` and re-throws any failure as `StorageWriteError` with a
  readable message (`:8-16`).
- Callers catch and toast: `useDailyTasks.ts:21-24`, `:32-34`.
- Covered: quota exceeded, blocked storage, DB closed.
- **Not** covered: a storage-failure *screen* (feature 8), and undo writes (§8).
- Failure mode today: write fails → toast → the row simply does not appear. No partial
  state, because every write is a single Dexie operation.

---

## 11. Recipes

### 11.1 Add a field end-to-end (`notes` on daily tasks)

Follow the compiler. It will point at every construction site.

1. `src/data/types.ts:14` — add `notes: string` to `DailyTask`.
2. `npx tsc --noEmit` — expect an error **only** at `dailyTasksRepo.ts:19` (the object
   literal). That error is the blast radius map.
3. `dailyTasksRepo.ts:19-27` — set `notes: ''`.
4. Add an update function next to `setDailyTaskDone`:
   `updateDailyTask(id, patch: Partial<DailyTask>)` → `db.dailyTasks.update(id, {...patch, updatedAt: nowIso()})`.
5. `useDailyTasks.ts` — expose it, snapshotting the old record first if it should be undoable.
6. `DailyList.tsx` — render a textarea; on blur call the new action.
7. Verify: typecheck → add a task → edit notes → reload → inspect the IndexedDB row.
8. Feature 7 later: add `notes` to the backup Zod schema, or import will reject the file.

Budget: under 30 minutes if you stop at step 7.

### 11.2 Add a derived count (feature 6)

Derive in the hook, never store. `useLiveQuery` already returns every row needed:
`tasks.filter(t => t.status === 'done').length` is the daily half of "Completed";
the cross-table total needs a second small query in a `useOverview` hook plus one repo
function per table. Do not add a `counts` table.

### 11.3 Add a new view (feature 4/5)

1. `src/screens/TimelineScreen.tsx` — new screen.
2. `src/app/App.tsx:7-12` — the `VIEWS` array already has the entry; `View` already has
   the id (`App.tsx:5`).
3. `App.tsx:31` — replace the placeholder branch with a real `switch`/ternary.
4. Feature code goes in `src/features/timeline/`, data access in `src/data/repos/`.

### 11.4 Rename a repo function

Rename the export, then `npx tsc --noEmit` lists every caller. Never rename by grep-replace
across `src/` — you would also rewrite the string `'Task added'`-style literals by accident.

---

## 12. Prediction drills

Break it on purpose; predict first, then run.

| Change | Prediction |
|---|---|
| Drop `dayKey` from the deps array at `useDailyTasks.ts:15` | Query never re-runs on midnight → yesterday's tasks stay on screen until reload |
| Import `db` in `DailyList` and call `db.dailyTasks.toArray()` | Build passes, data appears, **no live updates** — and rule 1 is violated |
| Add `notes` to `DailyTask` only | tsc fails at `dailyTasksRepo.ts:19` — the one construction site |
| Change the index to `'id, dayKey, status'` | `where('[dayKey+status]')` throws: key path not indexed |
| Remove `await` from `db.dailyTasks.add(task)` | `add` returns the record before the write; row may appear a tick late; a quota error becomes an unhandled rejection |
| Change `super('kairos')` to a new name | App looks empty; old rows orphaned in the previous database |
| Delete `dayKey` from a record | Row still stored, but the compound range excludes it → task disappears |
| Skip `guardWrite` | Quota/blocked-storage failure escapes as an unhandled rejection; no toast |
| `put()` where `add()` belongs | Same-id collision silently overwrites instead of erroring |

---

## 13. Manual test script (feature 1 acceptance)

Run `npm run dev`. Open DevTools → Application → IndexedDB → `kairos`.

| # | Action | Expected |
|---|---|---|
| 1 | Add "buy milk" | Row appears instantly; `open` count = 1 |
| 2 | Reload | Task still there, same `id`, same `createdAt` |
| 3 | Tick it | Strikethrough; counts 0 open / 1 done; `completedAt` non-null in the row |
| 4 | Untick | Back to open; `completedAt` is `null` |
| 5 | Delete it | Row disappears; toast "Task deleted" with Undo |
| 6 | Press Undo | Row returns; verify **same `id` and `createdAt`** as step 2, and `updatedAt` unchanged by the delete |
| 7 | Add, then Undo | Row is removed entirely (add-undo is a delete) |
| 8 | Complete, then Undo | `status`, `completedAt`, `updatedAt` all back to pre-toggle values |
| 9 | Submit empty/whitespace | Nothing added, no toast |
| 10 | Wait >5 s | Toast auto-dismisses; Undo no longer available |
| 11 | Two actions quickly | Only the latest toast (and its undo) survives |
| 12 | Change OS date to tomorrow, keep tab open | Day label and list switch within seconds without reload |
| 13 | DevTools → set the DB to offline/blocked (or fill quota) | Toast with a readable message; app does not crash or half-write |

---

## 14. Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-11-05 | React 19 + Vite, no router | Spec: no URL state; `useState<View>` is enough |
| 2026-11-05 | Dexie + `useLiveQuery` as the only store | Spec: no Redux/Zustand; Dexie already emits change events |
| 2026-11-05 | No test runner | Spec: verification is manual (§13) |
| 2026-11-05 | `zod` installed but unused | Feature 7; avoids a dependency detour later |
| 2026-11-06 | App + DB renamed **Kairos** / `kairos` | Product name; envelope `app` field now `"kairos"` |
| 2026-11-06 | Undo covers add as well as toggle/delete | Feature-1 text: "add, check-off, or delete" |
| 2026-11-06 | Single-slot toast | Spec permits most-recent-only undo |
| 2026-11-06 | `guardWrite` now, failure screen at feature 8 | Cheap to add, prevents silent write loss |
| 2026-11-06 | `timelineTasks` + `meta` created in v1 | Avoids a schema migration when 2/7 land |

### Open questions (from the spec, still unresolved)

1. Should the backup envelope include `meta`, so `lastBackupAt` survives restore?
2. Is Timeline's "completed collapsed" state persisted in `meta` or per session?
3. Does Overview's "Left today" include open daily tasks from earlier days?
4. Should restore-replace invalidate an in-flight undo toast?

Do not guess these in code; they change data shape or behaviour.

---

## Appendix A — glossary

| Term | Meaning here |
|---|---|
| **dayKey** | Local `YYYY-MM-DD` string; a task's day is fixed at creation |
| **repo** | `src/data/repos/*` — the only modules allowed to touch `db.*` |
| **hook** | Feature-level module owning `useLiveQuery` plus actions (`useDailyTasks`) |
| **derived state** | Computed from stored fields + `now` each render; never persisted (`expired`, counts) |
| **snapshot** | A shallow copy (`{...task}`) taken before a write so undo can `put()` it back |
| **guardWrite** | Wrapper that converts any Dexie failure into a `StorageWriteError` with a readable message |
| **live query** | Dexie subscription that re-runs when the underlying table changes |
