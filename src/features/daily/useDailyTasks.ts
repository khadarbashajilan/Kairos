import { useCallback, useSyncExternalStore } from 'react'
import {
  addDailyTask,
  deleteDailyTask,
  getDailyTasks,
  putDailyTask,
  setDailyTaskDone,
  subscribeToDailyTasks,
} from '../../data/repos/dailyTasksRepo'
import type { DailyTask } from '../../data/types'
import { useToast } from '../../shared/toast/ToastProvider'

const FALLBACK_ERROR = 'Could not save this change.'

export function useDailyTasks(dayKey: string) {
  const { show } = useToast()
  const allTasks = useSyncExternalStore(subscribeToDailyTasks, getDailyTasks)
  const tasks = allTasks.filter((task) => task.dayKey === dayKey)

  const run = useCallback(
    (write: () => void): boolean => {
      try {
        write()
        return true
      } catch (error) {
        show(error instanceof Error ? error.message : FALLBACK_ERROR)
        return false
      }
    },
    [show],
  )

  const add = useCallback(
    (title: string) => {
      if (!title.trim()) return
      if (run(() => addDailyTask(title, dayKey))) show('Task added')
    },
    [run, show, dayKey],
  )

  const toggle = useCallback(
    (task: DailyTask) => {
      const done = task.status !== 'done'
      if (run(() => setDailyTaskDone(task.id, done))) {
        show(done ? 'Task completed' : 'Task reopened')
      }
    },
    [run, show],
  )

  const remove = useCallback(
    (task: DailyTask) => {
      if (run(() => deleteDailyTask(task.id))) {
        show('Task deleted', () => putDailyTask(task))
      }
    },
    [run, show],
  )

  return { tasks, add, toggle, remove }
}
