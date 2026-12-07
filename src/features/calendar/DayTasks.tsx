import { useTasksForDay } from '../../data/hooks'
import { parseDayKey } from '../../shared/dates/dayKey'

interface DayTasksProps {
  dayKey: string
}

export function DayTasks({ dayKey }: DayTasksProps) {
  const tasks = useTasksForDay(dayKey)
  const doneCount = tasks.filter((task) => task.status === 'done').length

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
        {tasks.length - doneCount} open · {doneCount} done
      </p>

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
    </section>
  )
}
