import { AddTaskForm } from './AddTaskForm'
import { DailyItem } from './DailyItem'
import { useDailyTasks } from './useDailyTasks'

export function DailyList({ dayKey }: { dayKey: string }) {
  const { tasks, add, toggle, remove } = useDailyTasks(dayKey)
  const doneCount = tasks.filter((task) => task.status === 'done').length

  return (
    <section>
      <h2>Daily</h2>
      <p className="muted">
        {tasks.length - doneCount} open · {doneCount} done
      </p>

      <AddTaskForm onAdd={(title) => void add(title)} />

      {tasks.length === 0 ? (
        <p className="muted">Nothing for today yet.</p>
      ) : (
        <ul className="list">
          {tasks.map((task) => (
            <DailyItem
              key={task.id}
              task={task}
              onToggle={(t) => void toggle(t)}
              onRemove={(t) => void remove(t)}
            />
          ))}
        </ul>
      )}
    </section>
  )
}
