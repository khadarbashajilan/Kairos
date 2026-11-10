import { useCallback } from 'react'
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
import { useToast } from '../../shared/toast/ToastProvider'

const FALLBACK_ERROR = 'Could not save to this device.'

export function useDailyTasks(dayKey: string) {
  const { show } = useToast()
  const tasks = useLiveQuery(() => listDailyTasksByDay(dayKey), [dayKey], [])

  /** Runs a write. On failure shows an error toast and returns null. */
  const run = useCallback(
    async <T>(write: () => Promise<T>): Promise<{ value: T } | null> => {
      try {
        return { value: await guardWrite(write) }
      } catch (error) {
        show(error instanceof Error ? error.message : FALLBACK_ERROR)
        return null
      }
    },
    [show],
  )

  const add = useCallback(
    async (title: string) => {
      if (!title.trim()) return
      const result = await run(() => addDailyTask(title, dayKey))
      if (result) show('Task added', () => deleteDailyTask(result.value.id))
    },
    [run, show, dayKey],
  )

  const toggle = useCallback(
    async (task: DailyTask) => {
      const done = task.status !== 'done'
      const previous = { ...task }
      if (await run(() => setDailyTaskDone(task.id, done))) {
        show(done ? 'Task completed' : 'Task reopened', () => putDailyTask(previous))
      }
    },
    [run, show],
  )

  const remove = useCallback(
    async (task: DailyTask) => {
      if (await run(() => deleteDailyTask(task.id))) {
        show('Task deleted', () => putDailyTask(task))
      }
    },
    [run, show],
  )

  return { tasks, add, toggle, remove }
}
