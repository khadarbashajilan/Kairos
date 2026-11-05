import { useState, type FormEvent } from 'react'
import type { DailyTask } from '../../data/types'
import { useDailyTasks } from './useDailyTasks'

export function DailyList({ dayKey }: { dayKey: string }) {
  const { tasks, add, toggle, remove } = useDailyTasks(dayKey)
  const [title, setTitle] = useState('')

  const onSubmit = (event: FormEvent) => {
    event.preventDefault()
    const value = title.trim()
    if (!value) return
    setTitle('')
    void add(value)
  }

  return (
    <section>
      <h2>Daily</h2>
      <p className="muted">
        {tasks.filter((task) => task.status === 'open').length} open ·{' '}
        {tasks.filter((task) => task.status === 'done').length} done
      </p>

      <form onSubmit={onSubmit} className="row">
        <input
          value={title}
          onChange={(event) => setTitle(event.target.value)}
          placeholder="Add a task for today"
          aria-label="New daily task"
        />
        <button type="submit">Add</button>
      </form>

      {tasks.length === 0 ? (
        <p className="muted">Nothing for today yet.</p>
      ) : (
        <ul className="list">
          {tasks.map((task: DailyTask) => (
            <li key={task.id} className={task.status === 'done' ? 'done' : undefined}>
              <label>
                <input
                  type="checkbox"
                  checked={task.status === 'done'}
                  onChange={() => void toggle(task)}
                />
                <span>{task.title}</span>
              </label>
              <button type="button" onClick={() => void remove(task)}>
                Delete
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
