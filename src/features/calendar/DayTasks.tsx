import { useRoutinesForDay, useTasksForDay } from '../../data/hooks'
import { parseDayKey } from '../../shared/dates/dayKey'
import { RoutineOccurrences } from '../routines/RoutineOccurrences'

interface DayTasksProps {
  dayKey: string
}

export function DayTasks({ dayKey }: DayTasksProps) {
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

      <h3>Tasks</h3>
      {tasks.length === 0 ? (
        <p className="muted">No tasks on this day.</p>
      ) : (
        <ul className="list">
          {tasks.map((task) => (
            <li key={task.id} className={task.status === 'done' ? 'done' : undefined}>
              <label>
                <input
                  type="checkbox"
                  checked={task.status === 'done'}
                  disabled
                  readOnly
                />
                <span>{task.title}</span>
              </label>
            </li>
          ))}
        </ul>
      )}
      <h3>Routines</h3>
      <RoutineOccurrences occurrences={routines} />
    </section>
  )
}
