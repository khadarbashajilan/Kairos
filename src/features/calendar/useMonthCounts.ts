import { useMemo } from 'react'
import { useDailyTaskSnapshot, useRoutineSnapshot } from '../../data/hooks'
import { getRoutinesForDay } from '../../data/repos/routinesRepo'
import { buildMonthGrid, monthRange } from '../../shared/dates/calendar'

export type DayCounts = Record<string, { open: number; done: number }>

export function useMonthCounts(year: number, month: number): DayCounts {
  const [start, end] = monthRange(year, month)
  const tasks = useDailyTaskSnapshot()
  const routines = useRoutineSnapshot()

  return useMemo(() => {
    const counts: DayCounts = {}
    for (const task of tasks) {
      if (task.dayKey < start || task.dayKey > end) continue
      const entry = (counts[task.dayKey] ??= { open: 0, done: 0 })
      entry[task.status] += 1
    }
    if (routines.length > 0) {
      for (const dayKey of buildMonthGrid(year, month).flat()) {
        if (!dayKey) continue
        for (const occurrence of getRoutinesForDay(routines, dayKey)) {
          const entry = (counts[dayKey] ??= { open: 0, done: 0 })
          entry[occurrence.done ? 'done' : 'open'] += 1
        }
      }
    }
    return counts
  }, [tasks, routines, start, end, year, month])
}
