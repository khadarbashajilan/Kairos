import { useTasksForDay } from '../../data/hooks'
import { parseDayKey } from '../../shared/dates/dayKey'
import { TaskList } from '../tasks/TaskList'

interface DayTasksProps {
  dayKey: string
  today: string
}

export function DayTasks({ dayKey, today }: DayTasksProps) {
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

      <TaskList key={dayKey} dayKey={dayKey} today={today} showCounts={false} />
    </section>
  )
}
