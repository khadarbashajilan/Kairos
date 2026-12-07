import { useServiceWorker } from './useServiceWorker'

export function UpdateBanner() {
  const { offlineReady, needRefresh, applyUpdate, dismiss } = useServiceWorker()

  if (!offlineReady && !needRefresh) return null

  return (
    <div className="update-banner" role="status">
      <span>
        {needRefresh
          ? 'A new version is available. Refreshing clears this session’s notes and tasks.'
          : 'Ready to work offline.'}
      </span>
      {needRefresh && (
        <button type="button" onClick={() => void applyUpdate()}>
          Refresh
        </button>
      )}
      <button type="button" onClick={dismiss}>
        {needRefresh ? 'Later' : 'OK'}
      </button>
    </div>
  )
}
