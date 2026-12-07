import { useStorageInfo } from './useStorageInfo'

export function StoragePanel() {
  const { taskCount, noteCount } = useStorageInfo()

  return (
    <section>
      <h2>Current session</h2>
      <p>
        {taskCount} {taskCount === 1 ? 'task' : 'tasks'} · {noteCount}{' '}
        {noteCount === 1 ? 'note' : 'notes'}
      </p>
      <p className="muted">Reloading or closing this tab clears your notes and tasks.</p>
    </section>
  )
}
