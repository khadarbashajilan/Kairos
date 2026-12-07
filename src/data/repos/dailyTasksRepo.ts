import { dayKeyOf, parseDayKey } from '../../shared/dates/dayKey'
import { createMemoryStore } from '../createMemoryStore'
import type { DailyTask } from '../types'

const {
  getSnapshot: getDailyTasks,
  subscribe: subscribeToDailyTasks,
  setSnapshot: setDailyTasks,
} = createMemoryStore<readonly DailyTask[]>([])

export { getDailyTasks, subscribeToDailyTasks }

function taskFields(title: string, dayKey: string) {
  const trimmed = title.trim()
  if (!trimmed) throw new Error('Enter a task title.')
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dayKey) || dayKeyOf(parseDayKey(dayKey)) !== dayKey) {
    throw new Error('Enter a valid task date.')
  }
  if (dayKey < dayKeyOf(new Date())) throw new Error('Choose today or a future date.')
  return { title: trimmed, dayKey }
}

function getEditableTask(id: string) {
  const task = getDailyTasks().find((entry) => entry.id === id)
  if (!task) throw new Error('This task is unavailable.')
  if (task.dayKey < dayKeyOf(new Date())) throw new Error('Past tasks are read-only.')
  return task
}

export function addDailyTask(title: string, dayKey: string): void {
  putDailyTask({
    id: crypto.randomUUID(),
    ...taskFields(title, dayKey),
    status: 'open',
    createdAt: new Date().toISOString(),
  })
}

export function updateDailyTask(id: string, title: string, dayKey: string): void {
  putDailyTask({ ...getEditableTask(id), ...taskFields(title, dayKey) })
}

export function setDailyTaskDone(id: string, done: boolean): void {
  putDailyTask({ ...getEditableTask(id), status: done ? 'done' : 'open' })
}

export function deleteDailyTask(id: string): void {
  getEditableTask(id)
  setDailyTasks(getDailyTasks().filter((task) => task.id !== id))
}

export function putDailyTask(task: DailyTask): void {
  const tasks = getDailyTasks().filter((entry) => entry.id !== task.id)
  tasks.push(task)
  tasks.sort((a, b) => a.createdAt.localeCompare(b.createdAt) || a.id.localeCompare(b.id))
  setDailyTasks(tasks)
}
