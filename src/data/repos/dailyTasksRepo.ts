import { createMemoryStore } from '../createMemoryStore'
import type { DailyTask } from '../types'

const {
  getSnapshot: getDailyTasks,
  subscribe: subscribeToDailyTasks,
  setSnapshot: setDailyTasks,
} = createMemoryStore<readonly DailyTask[]>([])

export { getDailyTasks, subscribeToDailyTasks }

export function addDailyTask(title: string, dayKey: string): void {
  putDailyTask({
    id: crypto.randomUUID(),
    title: title.trim(),
    dayKey,
    status: 'open',
    createdAt: new Date().toISOString(),
  })
}

export function setDailyTaskDone(id: string, done: boolean): void {
  const status = done ? 'done' : 'open'
  setDailyTasks(
    getDailyTasks().map((task) => (task.id === id ? { ...task, status } : task)),
  )
}

export function deleteDailyTask(id: string): void {
  setDailyTasks(getDailyTasks().filter((task) => task.id !== id))
}

export function putDailyTask(task: DailyTask): void {
  const tasks = getDailyTasks().filter((entry) => entry.id !== task.id)
  tasks.push(task)
  tasks.sort((a, b) => a.createdAt.localeCompare(b.createdAt) || a.id.localeCompare(b.id))
  setDailyTasks(tasks)
}
