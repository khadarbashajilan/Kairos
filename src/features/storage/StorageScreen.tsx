import { useDailyTaskSnapshot, useNoteText } from '../../data/hooks'

export function StorageScreen() {
  const taskCount = useDailyTaskSnapshot().length
  const hasNote = useNoteText().length > 0

  return (
    <div>
      <h1>Storage</h1>
      <section>
        <h2>Current session</h2>
        <p>
          {taskCount} {taskCount === 1 ? 'task' : 'tasks'} ·{' '}
          {hasNote ? '1 note' : '0 notes'}
        </p>
        <p className="muted">
          Reloading or closing this tab clears your notes and tasks.
        </p>
      </section>
    </div>
  )
}
