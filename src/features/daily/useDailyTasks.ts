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

export function useDailyTasks(dayKey: string) {
  const { show } = useToast()
  const tasks = useLiveQuery(() => listDailyTasksByDay(dayKey), [dayKey], [])

  const run = async (write: () => Promise<void>) => {
    try {
      await guardWrite(write)
      return true
    } catch (error) {
      show(error instanceof Error ? error.message : 'Could not save to this device.')
      return false
    }
  }

  const add = async (title: string) => {
    if (!title.trim()) return
    try {
      const task = await guardWrite(() => addDailyTask(title, dayKey))
      show('Task added', () => deleteDailyTask(task.id))
    } catch (error) {
      show(error instanceof Error ? error.message : 'Could not save to this device.')
    }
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
