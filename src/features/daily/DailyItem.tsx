import { memo, useState, type FormEvent } from 'react'
import type { DailyTask } from '../../data/types'

interface DailyItemProps {
  task: DailyTask
  today: string
  onEdit: (id: string, title: string, dayKey: string) => boolean
  onToggle: (task: DailyTask) => void
  onRemove: (task: DailyTask) => void
}

export const DailyItem = memo(function DailyItem({
  task,
  today,
  onEdit,
  onToggle,
  onRemove,
}: DailyItemProps) {
  const done = task.status === 'done'
  const readOnly = task.dayKey < today
  const [editing, setEditing] = useState(false)

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    if (
      onEdit(task.id, String(fields.get('title') ?? ''), String(fields.get('date') ?? ''))
    ) {
      setEditing(false)
    }
  }

  if (editing && !readOnly) {
    return (
      <li>
        <form onSubmit={save} className="task-edit-form">
          <label>
            Task title
            <input name="title" defaultValue={task.title} required />
          </label>
          <label>
            Task date
            <input
              name="date"
              type="date"
              defaultValue={task.dayKey}
              min={today}
              required
            />
          </label>
          <div className="row">
            <button type="submit">Save task</button>
            <button type="button" onClick={() => setEditing(false)}>
              Cancel
            </button>
          </div>
        </form>
      </li>
    )
  }

  return (
    <li className={done ? 'done' : undefined}>
      <label>
        <input
          type="checkbox"
          checked={done}
          disabled={readOnly}
          onChange={() => onToggle(task)}
        />
        <span>{task.title}</span>
      </label>
      {!readOnly && (
        <div className="row">
          <button
            type="button"
            aria-label={`Edit ${task.title}`}
            onClick={() => setEditing(true)}
          >
            Edit
          </button>
          <button
            type="button"
            aria-label={`Delete ${task.title}`}
            onClick={() => onRemove(task)}
          >
            Delete
          </button>
        </div>
      )}
    </li>
  )
})
