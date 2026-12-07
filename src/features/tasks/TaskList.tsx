import { AddTaskForm } from './AddTaskForm'
import { TaskItem } from './TaskItem'
import { useTasks } from './useTasks'

interface TaskListProps {
  dayKey: string
  today: string
  showCounts?: boolean
}

export function TaskList({ dayKey, today, showCounts = true }: TaskListProps) {
  const { tasks, add, edit, toggle, remove } = useTasks(dayKey)
  const doneCount = tasks.filter((task) => task.status === 'done').length
  const Heading = showCounts ? 'h2' : 'h3'

  return (
    <section>
      <Heading>Tasks</Heading>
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
            <TaskItem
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
