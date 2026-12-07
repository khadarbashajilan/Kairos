import { AddTaskForm } from './AddTaskForm'
import { DailyItem } from './DailyItem'
import { useDailyTasks } from './useDailyTasks'

interface DailyListProps {
  dayKey: string
  today: string
  showCounts?: boolean
}

export function DailyList({ dayKey, today, showCounts = true }: DailyListProps) {
  const { tasks, add, edit, toggle, remove } = useDailyTasks(dayKey)
  const doneCount = tasks.filter((task) => task.status === 'done').length
  const Heading = showCounts ? 'h2' : 'h3'

  return (
    <section>
      <Heading>{showCounts ? 'Daily' : 'Tasks'}</Heading>
      {showCounts && (
        <p className="muted">
          {tasks.length - doneCount} open · {doneCount} done
        </p>
      )}

      {dayKey >= today && <AddTaskForm onAdd={add} />}

      {tasks.length === 0 ? (
        <p className="muted">
          {showCounts ? 'Nothing for today yet.' : 'No tasks on this day.'}
        </p>
      ) : (
        <ul className="list">
          {tasks.map((task) => (
            <DailyItem
              key={task.id}
              task={task}
              today={today}
              onEdit={edit}
              onToggle={toggle}
              onRemove={remove}
            />
          ))}
        </ul>
      )}
    </section>
  )
}
