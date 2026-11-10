import Dexie from 'dexie'
import { db } from '../db'
import type { DailyTask } from '../types'

const nowIso = () => new Date().toISOString()

export async function listDailyTasksByDay(dayKey: string): Promise<DailyTask[]> {
  const rows = await db.dailyTasks
    .where('[dayKey+status]')
    .between([dayKey, Dexie.minKey], [dayKey, Dexie.maxKey])
    .toArray()
  return rows.sort(
    (a, b) => a.createdAt.localeCompare(b.createdAt) || a.id.localeCompare(b.id),
  )
}

export async function addDailyTask(title: string, dayKey: string): Promise<DailyTask> {
  const ts = nowIso()
  const task: DailyTask = {
    id: crypto.randomUUID(),
    title: title.trim(),
    dayKey,
    status: 'open',
    completedAt: null,
    createdAt: ts,
    updatedAt: ts,
  }
  await db.dailyTasks.add(task)
  return task
}

export async function setDailyTaskDone(id: string, done: boolean): Promise<void> {
  await db.dailyTasks.update(id, {
    status: done ? 'done' : 'open',
    completedAt: done ? nowIso() : null,
    updatedAt: nowIso(),
  })
}

export async function deleteDailyTask(id: string): Promise<void> {
  await db.dailyTasks.delete(id)
}

export async function putDailyTask(task: DailyTask): Promise<void> {
  await db.dailyTasks.put(task)
}

/** All tasks whose dayKey is within [startKey, endKey], inclusive. */
export async function listDailyTasksInRange(
  startKey: string,
  endKey: string,
): Promise<DailyTask[]> {
  return db.dailyTasks
    .where('[dayKey+status]')
    .between([startKey, Dexie.minKey], [endKey, Dexie.maxKey])
    .toArray()
}

export function countDailyTasks(): Promise<number> {
  return db.dailyTasks.count()
}
