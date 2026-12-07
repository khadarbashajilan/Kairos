import { useState, type FormEvent } from 'react'

interface AddTaskFormProps {
  onAdd: (title: string) => boolean
}

export function AddTaskForm({ onAdd }: AddTaskFormProps) {
  const [title, setTitle] = useState('')

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    if (onAdd(title)) setTitle('')
  }

  return (
    <form onSubmit={handleSubmit} className="row">
      <input
        value={title}
        onChange={(event) => setTitle(event.target.value)}
        placeholder="Add a task"
        aria-label="New daily task"
        required
      />
      <button type="submit">Add</button>
    </form>
  )
}
