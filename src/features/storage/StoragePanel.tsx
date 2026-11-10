import { formatBytes } from '../../shared/format/bytes'
import { useStorageInfo } from './useStorageInfo'

function formatPercent(percent: number): string {
  return percent < 0.01 ? '<0.01%' : `${percent.toFixed(2)}%`
}

export function StoragePanel() {
  const { estimate, taskCount, noteCount } = useStorageInfo()

  if (estimate.status === 'loading') return <p className="muted">Reading storage…</p>
  if (estimate.status === 'unsupported') {
    return <p className="muted">Storage info is not available in this browser.</p>
  }

  const { usage, quota, persisted } = estimate
  const percent = quota > 0 ? (usage / quota) * 100 : 0

  return (
    <section>
      <h2>Browser storage</h2>
      <progress className="storage-bar" value={usage} max={quota || 1} />
      <p>
        {formatBytes(usage)} used of {formatBytes(quota)} ({formatPercent(percent)})
      </p>
      <p className="muted">Remaining: {formatBytes(Math.max(quota - usage, 0))}</p>
      <p className="muted">
        Persistent:{' '}
        {persisted ? 'Yes' : 'No (the browser may clear data if the disk is low)'}
      </p>
      <p className="muted">
        Stored here: {taskCount} {taskCount === 1 ? 'task' : 'tasks'},{' '}
        {noteCount > 0 ? 'a note' : 'no note'}
      </p>
      <p className="muted">
        Usage covers everything this site stores, and the browser rounds the numbers.
        Updates every few seconds.
      </p>
    </section>
  )
}
