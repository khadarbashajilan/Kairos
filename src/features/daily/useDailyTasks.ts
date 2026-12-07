import { useCallback } from 'react'
import { useTasksForDay } from '../../data/hooks'
import {
  addDailyTask,
  deleteDailyTask,
  putDailyTask,
  setDailyTaskDone,
  updateDailyTask,
} from '../../data/repos/dailyTasksRepo'
import type { DailyTask } from '../../data/types'
import { useToast } from '../../shared/toast/ToastProvider'

const FALLBACK_ERROR = 'Could not save this change.'

export function useDailyTasks(dayKey: string) {
  const { show } = useToast()
  const tasks = useTasksForDay(dayKey)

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
      const saved = run(() => addDailyTask(title, dayKey))
      if (saved) show('Task added')
      return saved
    },
    [run, show, dayKey],
  )

  const edit = useCallback(
    (id: string, title: string, newDayKey: string) => {
      const saved = run(() => updateDailyTask(id, title, newDayKey))
      if (saved) show(newDayKey === dayKey ? 'Task updated' : 'Task moved')
      return saved
    },
    [dayKey, run, show],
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

  return { tasks, add, edit, toggle, remove }
}
