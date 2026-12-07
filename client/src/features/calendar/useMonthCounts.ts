import { useMemo } from 'react'
import { useTaskSnapshot } from '../../data/hooks'
import { monthRange } from '../../shared/dates/calendar'

export type DayCounts = Record<string, { open: number; done: number }>

export function useMonthCounts(year: number, month: number): DayCounts {
  const [start, end] = monthRange(year, month)
  const tasks = useTaskSnapshot()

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
