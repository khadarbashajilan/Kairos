import { useLiveQuery } from 'dexie-react-hooks'
import { listDailyTasksByDay } from '../../data/repos/dailyTasksRepo'

/** Read-only live list of the tasks created on one day. */
export function useDayTasks(dayKey: string) {
  return useLiveQuery(() => listDailyTasksByDay(dayKey), [dayKey], [])
}
