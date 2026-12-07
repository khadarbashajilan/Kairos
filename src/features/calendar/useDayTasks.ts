import { useSyncExternalStore } from 'react'
import { getDailyTasks, subscribeToDailyTasks } from '../../data/repos/dailyTasksRepo'

/** Read-only live list of the tasks created on one day. */
export function useDayTasks(dayKey: string) {
  const tasks = useSyncExternalStore(subscribeToDailyTasks, getDailyTasks)
  return tasks.filter((task) => task.dayKey === dayKey)
}
