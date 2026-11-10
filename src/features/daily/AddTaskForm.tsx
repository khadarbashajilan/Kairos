import { useState, type FormEvent } from 'react'

interface AddTaskFormProps {
  onAdd: (title: string) => void | Promise<void>
}

export function AddTaskForm({ onAdd }: AddTaskFormProps) {
  const [title, setTitle] = useState('')

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault()
    const value = title.trim()
    if (!value) return
    setTitle('')
    onAdd(value)
  }

  return (
    <form onSubmit={handleSubmit} className="row">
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
