import { useState, type FormEvent } from 'react'

export function AddTaskForm({ onAdd }: { onAdd: (title: string) => void }) {
  const [title, setTitle] = useState('')

  const onSubmit = (event: FormEvent) => {
    event.preventDefault()
    const value = title.trim()
    if (!value) return
    setTitle('')
    onAdd(value)
  }

  return (
    <form onSubmit={onSubmit} className="row">
      <input
        value={title}
        onChange={(event) => setTitle(event.target.value)}
        placeholder="Add a task for today"
        aria-label="New daily task"
      />
      <button type="submit">Add</button>
    </form>
  )
}
