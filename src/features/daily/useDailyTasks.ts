import { useLiveQuery } from 'dexie-react-hooks'
import {
  addDailyTask,
  deleteDailyTask,
  listDailyTasksByDay,
  putDailyTask,
  setDailyTaskDone,
} from '../../data/repos/dailyTasksRepo'
import type { DailyTask } from '../../data/types'
import { guardWrite } from '../../shared/errors/guardWrite'
import { useToast } from '../../shared/toast'

const FALLBACK_ERROR = 'Could not save to this device.'

export function useDailyTasks(dayKey: string) {
  const { show } = useToast()
  const tasks = useLiveQuery(() => listDailyTasksByDay(dayKey), [dayKey], [])

  /** Runs a write; on failure shows a toast and returns null. */
  const run = async <T,>(write: () => Promise<T>): Promise<{ value: T } | null> => {
    try {
      return { value: await guardWrite(write) }
    } catch (error) {
      show(error instanceof Error ? error.message : FALLBACK_ERROR)
      return null
    }
  }

  const add = async (title: string) => {
    if (!title.trim()) return
    const result = await run(() => addDailyTask(title, dayKey))
    if (result) show('Task added', () => deleteDailyTask(result.value.id))
  }

  const toggle = async (task: DailyTask) => {
    const done = task.status !== 'done'
    const previous = { ...task }
    if (await run(() => setDailyTaskDone(task.id, done))) {
      show(done ? 'Task completed' : 'Task reopened', () => putDailyTask(previous))
    }
  }

  const remove = async (task: DailyTask) => {
    if (await run(() => deleteDailyTask(task.id))) {
      show('Task deleted', () => putDailyTask(task))
    }
  }

  return { tasks, add, toggle, remove }
}
