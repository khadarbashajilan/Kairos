import { useMemo, useSyncExternalStore } from 'react'
import { getDailyTasks, subscribeToDailyTasks } from '../../data/repos/dailyTasksRepo'
import { monthRange } from '../../shared/dates/calendar'

export type DayCounts = Record<string, { open: number; done: number }>

/** Open/done task counts per day for one month, kept live. */
export function useMonthCounts(year: number, month: number): DayCounts {
  const [start, end] = monthRange(year, month)
  const tasks = useSyncExternalStore(subscribeToDailyTasks, getDailyTasks)

  return useMemo(() => {
    const counts: DayCounts = {}
    for (const task of tasks) {
      if (task.dayKey < start || task.dayKey > end) continue
      const entry = (counts[task.dayKey] ??= { open: 0, done: 0 })
      entry[task.status] += 1
    }
    return counts
  }, [tasks, start, end])
}
