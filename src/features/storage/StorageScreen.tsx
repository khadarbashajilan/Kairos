import { useDailyTaskSnapshot, useNotes, useRoutineSnapshot } from '../../data/hooks'

export function StorageScreen() {
  const taskCount = useDailyTaskSnapshot().length
  const noteCount = useNotes().length
  const routineCount = useRoutineSnapshot().length

  return (
    <div>
      <h1>Storage</h1>
      <section>
        <h2>Current session</h2>
        <p>
          {taskCount} {taskCount === 1 ? 'task' : 'tasks'} · {noteCount}{' '}
          {noteCount === 1 ? 'note' : 'notes'}
        </p>
        <p>
          {routineCount} {routineCount === 1 ? 'routine' : 'routines'}
        </p>
        <p className="muted">Reloading or closing this tab clears this session’s data.</p>
      </section>
    </div>
  )
}
