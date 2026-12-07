import { dayKeyOf, parseDayKey } from '../../shared/dates/dayKey'
import { createMemoryStore } from '../createMemoryStore'
import type { Task } from '../types'

const {
  getSnapshot: getTasks,
  subscribe: subscribeToTasks,
  setSnapshot: setTasks,
} = createMemoryStore<readonly Task[]>([])

export { getTasks, subscribeToTasks }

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
  const task = getTasks().find((entry) => entry.id === id)
  if (!task) throw new Error('This task is unavailable.')
  if (task.dayKey < dayKeyOf(new Date())) throw new Error('Past tasks are read-only.')
  return task
}

export function addTask(title: string, dayKey: string): void {
  putTask({
    id: crypto.randomUUID(),
    ...taskFields(title, dayKey),
    status: 'open',
    createdAt: new Date().toISOString(),
  })
}

export function updateTask(id: string, title: string, dayKey: string): void {
  putTask({ ...getEditableTask(id), ...taskFields(title, dayKey) })
}

export function setTaskDone(id: string, done: boolean): void {
  putTask({ ...getEditableTask(id), status: done ? 'done' : 'open' })
}

export function deleteTask(id: string): void {
  getEditableTask(id)
  setTasks(getTasks().filter((task) => task.id !== id))
}

export function putTask(task: Task): void {
  const tasks = getTasks().filter((entry) => entry.id !== task.id)
  tasks.push(task)
  tasks.sort((a, b) => a.createdAt.localeCompare(b.createdAt) || a.id.localeCompare(b.id))
  setTasks(tasks)
}
