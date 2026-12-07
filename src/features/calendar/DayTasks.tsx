import { useRoutinesForDay, useTasksForDay } from '../../data/hooks'
import { parseDayKey } from '../../shared/dates/dayKey'
import { DailyList } from '../daily/DailyList'
import { RoutineOccurrences } from '../routines/RoutineOccurrences'

interface DayTasksProps {
  dayKey: string
  today: string
}

export function DayTasks({ dayKey, today }: DayTasksProps) {
  const tasks = useTasksForDay(dayKey)
  const routines = useRoutinesForDay(dayKey)
  const doneCount =
    tasks.filter((task) => task.status === 'done').length +
    routines.filter((routine) => routine.done).length
  const total = tasks.length + routines.length

  return (
    <section>
      <h2>
        {parseDayKey(dayKey).toLocaleDateString(undefined, {
          weekday: 'long',
          day: 'numeric',
          month: 'long',
          year: 'numeric',
        })}
      </h2>
      <p className="muted">
        {total - doneCount} open · {doneCount} done
      </p>

      <DailyList key={dayKey} dayKey={dayKey} today={today} showCounts={false} />
      <h3>Routines</h3>
      <RoutineOccurrences occurrences={routines} />
    </section>
  )
}
