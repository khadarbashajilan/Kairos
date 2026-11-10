import { memo } from 'react'
import type { DailyTask } from '../../data/types'

interface DailyItemProps {
  task: DailyTask
  onToggle: (task: DailyTask) => void | Promise<void>
  onRemove: (task: DailyTask) => void | Promise<void>
}

export const DailyItem = memo(function DailyItem({
  task,
  onToggle,
  onRemove,
}: DailyItemProps) {
  const done = task.status === 'done'

  return (
    <li className={done ? 'done' : undefined}>
      <label>
        <input type="checkbox" checked={done} onChange={() => onToggle(task)} />
        <span>{task.title}</span>
      </label>
      <button type="button" onClick={() => onRemove(task)}>
        Delete
      </button>
    </li>
  )
})
